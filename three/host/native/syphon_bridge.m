#import "syphon_bridge.h"

#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#import <CoreMedia/CoreMedia.h>
#import <CoreVideo/CoreVideo.h>
#import <Foundation/Foundation.h>
#import <IOSurface/IOSurface.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <Syphon/Syphon.h>
#include <math.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RING_SLOTS 3
#define MAX_SCK_START_ATTEMPTS 15
#define MAX_SCK_RESTARTS 5

static id<NSObject> gActivityToken = nil;

void vj_begin_latency_critical_activity(void) {
    @autoreleasepool {
        if (!gActivityToken) {
            NSActivityOptions opts = NSActivityUserInitiatedAllowingIdleSystemSleep |
                                     NSActivityLatencyCritical;
            gActivityToken = [[NSProcessInfo processInfo]
                beginActivityWithOptions:opts
                                  reason:@"bossi3dj three host real-time Syphon publishing"];
        }
    }
}

double vj_monotonic_ms(void) {
    return CACurrentMediaTime() * 1000.0;
}

static NSScreen *pick_screen_for_pixels(NSScreen *preferred, uint32_t pixel_w, uint32_t pixel_h) {
    NSArray<NSScreen *> *screens = [NSScreen screens];
    if (preferred) {
        CGFloat s = preferred.backingScaleFactor > 0.0 ? preferred.backingScaleFactor : 1.0;
        if (llround(preferred.frame.size.width * s) >= (long long)pixel_w &&
            llround(preferred.frame.size.height * s) >= (long long)pixel_h) {
            return preferred;
        }
    }
    for (NSScreen *scr in screens) {
        CGFloat s = scr.backingScaleFactor > 0.0 ? scr.backingScaleFactor : 1.0;
        if (llround(scr.frame.size.width * s) >= (long long)pixel_w &&
            llround(scr.frame.size.height * s) >= (long long)pixel_h) {
            return scr;
        }
    }
    return preferred ?: [NSScreen mainScreen] ?: (screens.count > 0 ? screens[0] : nil);
}

double vj_best_screen_scale_factor(uint32_t pixel_w, uint32_t pixel_h) {
    @autoreleasepool {
        NSScreen *screen = pick_screen_for_pixels([NSScreen mainScreen], pixel_w, pixel_h);
        CGFloat scale = screen ? screen.backingScaleFactor : 1.0;
        return scale > 0.0 ? (double)scale : 1.0;
    }
}

static void fill_screen_info(NSScreen *screen, VJWindowInfo *info) {
    if (!screen) {
        snprintf(info->display_name, sizeof(info->display_name), "unknown");
        return;
    }
    NSNumber *screenNum = screen.deviceDescription[@"NSScreenNumber"];
    CGDirectDisplayID did = screenNum ? (CGDirectDisplayID)screenNum.unsignedIntValue : CGMainDisplayID();
    info->display_id = (uint32_t)did;

    CGFloat scale = screen.backingScaleFactor > 0.0 ? screen.backingScaleFactor : 1.0;
    info->display_px_w = (uint32_t)llround(screen.frame.size.width * scale);
    info->display_px_h = (uint32_t)llround(screen.frame.size.height * scale);

    double hz = 0.0;
    CGDisplayModeRef mode = CGDisplayCopyDisplayMode(did);
    if (mode) {
        hz = CGDisplayModeGetRefreshRate(mode);
        CGDisplayModeRelease(mode);
    }
    if (hz <= 0.0 && [screen respondsToSelector:@selector(maximumFramesPerSecond)]) {
        hz = (double)[screen maximumFramesPerSecond];
    }
    info->display_hz = hz > 0.0 ? hz : 60.0;

    NSString *name = [screen respondsToSelector:@selector(localizedName)] ? screen.localizedName : @"Display";
    snprintf(info->display_name, sizeof(info->display_name), "%s", name ? name.UTF8String : "Display");
}

static void apply_window_frame(NSWindow *win, NSScreen *screen, CGFloat logicalW, CGFloat logicalH) {
    [win setMinSize:NSMakeSize(logicalW, logicalH)];
    [win setMaxSize:NSMakeSize(logicalW, logicalH)];

    NSPoint origin = NSMakePoint(0.0, 0.0);
    if (screen) {
        NSRect vf = screen.visibleFrame;
        NSRect sf = screen.frame;
        if (logicalW <= vf.size.width && logicalH <= vf.size.height) {
            CGFloat x = vf.origin.x + fmin(24.0, (vf.size.width - logicalW) * 0.5);
            CGFloat y = vf.origin.y + vf.size.height - logicalH - fmin(24.0, (vf.size.height - logicalH) * 0.5);
            if (y < vf.origin.y) y = vf.origin.y;
            origin = NSMakePoint(x, y);
        } else {
            // Borderless window spans full screen frame (e.g. 1920x1080 on a 1920x1080 1x display).
            origin = sf.origin;
        }
    }

    NSRect contentRect = NSMakeRect(origin.x, origin.y, logicalW, logicalH);
    NSRect frameRect = [win frameRectForContentRect:contentRect];
    [win setFrame:frameRect display:YES];
    [win setContentSize:NSMakeSize(logicalW, logicalH)];
}

VJWindowInfo vj_window_prepare(void *ns_window_ptr, uint32_t pixel_w, uint32_t pixel_h) {
    VJWindowInfo info;
    memset(&info, 0, sizeof(info));
    @autoreleasepool {
        if (!ns_window_ptr) return info;
        NSWindow *win = (__bridge NSWindow *)ns_window_ptr;
        NSScreen *screen = pick_screen_for_pixels(win.screen ?: [NSScreen mainScreen], pixel_w, pixel_h);

        CGFloat scale = (screen && screen.backingScaleFactor > 0.0)
                            ? screen.backingScaleFactor
                            : (win.backingScaleFactor > 0.0 ? win.backingScaleFactor : 1.0);
        if (scale <= 0.0) scale = 1.0;

        [win setHasShadow:NO];
        [win setOpaque:YES];
        [win setBackgroundColor:[NSColor blackColor]];
        [win setCollectionBehavior:(win.collectionBehavior | NSWindowCollectionBehaviorCanJoinAllSpaces)];

        CGFloat logicalW = (CGFloat)pixel_w / scale;
        CGFloat logicalH = (CGFloat)pixel_h / scale;
        apply_window_frame(win, screen, logicalW, logicalH);
        [win orderFrontRegardless];

        // Re-check actual window backingScaleFactor after placing on the target display.
        CGFloat actualScale = win.backingScaleFactor > 0.0 ? win.backingScaleFactor : scale;
        if (fabs(actualScale - scale) > 0.001) {
            scale = actualScale;
            logicalW = (CGFloat)pixel_w / scale;
            logicalH = (CGFloat)pixel_h / scale;
            apply_window_frame(win, win.screen ?: screen, logicalW, logicalH);
        }

        NSScreen *finalScreen = win.screen ?: screen;
        fill_screen_info(finalScreen, &info);

        NSRect contentBounds = win.contentView ? win.contentView.bounds : [win contentRectForFrameRect:win.frame];
        NSRect backingRect = [win convertRectToBacking:contentBounds];
        info.scale = (double)actualScale;
        info.logical_w = (uint32_t)llround(contentBounds.size.width);
        info.logical_h = (uint32_t)llround(contentBounds.size.height);
        info.backing_w = (uint32_t)llround(backingRect.size.width);
        info.backing_h = (uint32_t)llround(backingRect.size.height);
        info.exact_backing = (info.backing_w == pixel_w && info.backing_h == pixel_h);

        NSInteger winNum = [win windowNumber];
        info.window_id = winNum > 0 ? (uint32_t)winNum : 0;
    }
    return info;
}

@interface VJSyphonController : NSObject <SCStreamOutput, SCStreamDelegate> {
@public
    _Atomic bool _stopped;
    _Atomic uint64_t _nextFrameId;
}
@property (nonatomic, strong) id<MTLDevice> device;
@property (nonatomic, strong) id<MTLCommandQueue> commandQueue;
@property (nonatomic, strong) SyphonMetalServer *server;
@property (nonatomic, strong) NSMutableArray<id<MTLTexture>> *ringTextures;
@property (nonatomic, assign) NSUInteger ringIndex;
@property (nonatomic, strong) dispatch_semaphore_t ringSemaphore;
@property (nonatomic, strong) dispatch_group_t inflightGpuGroup;
@property (nonatomic, strong) NSLock *stateLock;
@property (nonatomic, strong) NSLock *callbackLock;
@property (nonatomic, assign) uint32_t width;
@property (nonatomic, assign) uint32_t height;
@property (nonatomic, assign) uint32_t targetWindowID;
@property (nonatomic, strong) SCStream *stream;
@property (nonatomic, strong) dispatch_queue_t captureQueue;
@property (nonatomic, assign) SckFrameCallback sckCallback;
@property (nonatomic, assign) GpuCompleteCallback gpuCallback;
@property (nonatomic, assign) SckErrorCallback errorCallback;
@property (nonatomic, assign) void *callbackUserData;
@property (nonatomic, assign) uint64_t nonCompleteCount;
@property (nonatomic, assign) int restartCount;
@property (nonatomic, assign) uint64_t framesSinceStart;
@property (nonatomic, assign) BOOL loggedFirstSckSurface;
@end

@implementation VJSyphonController

- (nullable instancetype)initWithName:(NSString *)name
                                width:(uint32_t)w
                               height:(uint32_t)h
                          gpuCallback:(GpuCompleteCallback)gpuCb
                             userData:(void *)userData {
    self = [super init];
    if (!self) return nil;

    atomic_init(&_stopped, false);
    atomic_init(&_nextFrameId, 0);

    _stateLock = [[NSLock alloc] init];
    _callbackLock = [[NSLock alloc] init];
    _inflightGpuGroup = dispatch_group_create();
    _gpuCallback = gpuCb;
    _callbackUserData = userData;

    _device = MTLCreateSystemDefaultDevice();
    if (!_device) {
        fprintf(stderr, "syphon_bridge: MTLCreateSystemDefaultDevice failed\n");
        return nil;
    }
    _commandQueue = [_device newCommandQueue];
    if (!_commandQueue) {
        fprintf(stderr, "syphon_bridge: newCommandQueue failed\n");
        return nil;
    }
    _server = [[SyphonMetalServer alloc] initWithName:name device:_device options:nil];
    if (!_server) {
        fprintf(stderr, "syphon_bridge: SyphonMetalServer init failed for %s\n", name.UTF8String);
        return nil;
    }

    _width = w;
    _height = h;
    _ringIndex = 0;
    _ringSemaphore = dispatch_semaphore_create(RING_SLOTS);
    _ringTextures = [NSMutableArray arrayWithCapacity:RING_SLOTS];

    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm
                                                                                    width:w
                                                                                   height:h
                                                                                mipmapped:NO];
    desc.storageMode = MTLStorageModeShared;
    desc.usage = MTLTextureUsageShaderRead;
    for (int i = 0; i < RING_SLOTS; i++) {
        id<MTLTexture> tex = [_device newTextureWithDescriptor:desc];
        if (!tex) {
            fprintf(stderr, "syphon_bridge: failed creating upload ring texture %d\n", i);
            return nil;
        }
        [_ringTextures addObject:tex];
    }
    return self;
}

- (void)reportErrorFatal:(BOOL)fatal message:(NSString *)message {
    fprintf(stderr, "syphon_bridge: %s: %s\n", fatal ? "FATAL" : "WARN", message.UTF8String);
    fflush(stderr);

    [self.callbackLock lock];
    SckErrorCallback cb = (!atomic_load(&_stopped)) ? self.errorCallback : NULL;
    void *ud = self.callbackUserData;
    if (cb) {
        cb(ud, fatal ? true : false, message.UTF8String);
    }
    [self.callbackLock unlock];
}

- (double)publishRgba:(const uint8_t *)bytes
               length:(size_t)len
                width:(uint32_t)w
               height:(uint32_t)h
           outFrameId:(uint64_t *)outFrameId {
    if (atomic_load(&_stopped) || !bytes) return -1.0;
    if (w != self.width || h != self.height) return -1.0;
    size_t expected = (size_t)w * (size_t)h * 4;
    if (len != expected) return -1.0;

    dispatch_time_t waitTime = dispatch_time(DISPATCH_TIME_NOW, 100 * NSEC_PER_MSEC);
    if (dispatch_semaphore_wait(self.ringSemaphore, waitTime) != 0) {
        return -1.0;
    }
    if (atomic_load(&_stopped)) {
        dispatch_semaphore_signal(self.ringSemaphore);
        return -1.0;
    }

    double t0 = CACurrentMediaTime() * 1000.0;
    id<MTLTexture> tex = nil;
    [self.stateLock lock];
    tex = self.ringTextures[self.ringIndex % RING_SLOTS];
    self.ringIndex = (self.ringIndex + 1) % RING_SLOTS;
    [self.stateLock unlock];

    MTLRegion region = MTLRegionMake2D(0, 0, w, h);
    [tex replaceRegion:region mipmapLevel:0 withBytes:bytes bytesPerRow:(NSUInteger)w * 4];

    uint64_t frameId = atomic_fetch_add(&_nextFrameId, 1) + 1;
    if (outFrameId) *outFrameId = frameId;

    id<MTLCommandBuffer> cmd = [self.commandQueue commandBuffer];
    // Syphon's shared IOSurface uses OpenGL bottom-up convention.
    // WebGL gl.readPixels bytes are already bottom-up, so flipped=NO publishes upright.
    [self.server publishFrameTexture:tex
                     onCommandBuffer:cmd
                         imageRegion:NSMakeRect(0, 0, w, h)
                             flipped:NO];

    dispatch_group_t gpuGroup = self.inflightGpuGroup;
    dispatch_semaphore_t sem = self.ringSemaphore;
    dispatch_group_enter(gpuGroup);
    VJSyphonController *strongSelf = self;
    [cmd addCompletedHandler:^(id<MTLCommandBuffer> completed) {
        double gpuMs = (completed.GPUEndTime > completed.GPUStartTime)
                           ? (completed.GPUEndTime - completed.GPUStartTime) * 1000.0
                           : -1.0;
        if (gpuMs >= 0.0) {
            [strongSelf.callbackLock lock];
            if (!atomic_load(&strongSelf->_stopped) && strongSelf.gpuCallback) {
                strongSelf.gpuCallback(strongSelf.callbackUserData, frameId, gpuMs);
            }
            [strongSelf.callbackLock unlock];
        }
        dispatch_semaphore_signal(sem);
        dispatch_group_leave(gpuGroup);
    }];
    [cmd commit];

    return CACurrentMediaTime() * 1000.0 - t0;
}

- (void)startSckForWindowID:(uint32_t)windowID
                      width:(uint32_t)w
                     height:(uint32_t)h
                    attempt:(int)attempt {
    if (atomic_load(&_stopped)) return;

    __weak typeof(self) weakSelf = self;
    [SCShareableContent getShareableContentExcludingDesktopWindows:YES
                                               onScreenWindowsOnly:NO
                                                 completionHandler:^(SCShareableContent *content, NSError *error) {
        __strong typeof(weakSelf) strongSelf = weakSelf;
        if (!strongSelf || atomic_load(&strongSelf->_stopped)) return;

        if (error || !content) {
            BOOL permissionDenied = (error && [error.domain isEqualToString:SCStreamErrorDomain] &&
                                     error.code == SCStreamErrorUserDeclined);
            NSString *errDesc = error ? error.localizedDescription : @"nil shareable content";
            if (permissionDenied) {
                [strongSelf reportErrorFatal:YES
                                     message:[NSString stringWithFormat:@"Screen Recording permission declined: %@", errDesc]];
                return;
            }
            if (attempt + 1 < MAX_SCK_START_ATTEMPTS) {
                fprintf(stderr, "syphon_bridge: SCShareableContent retry %d/%d: %s\n",
                        attempt + 1, MAX_SCK_START_ATTEMPTS, errDesc.UTF8String);
                fflush(stderr);
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 100 * NSEC_PER_MSEC),
                               dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
                    [strongSelf startSckForWindowID:windowID width:w height:h attempt:attempt + 1];
                });
            } else {
                [strongSelf reportErrorFatal:YES
                                     message:[NSString stringWithFormat:@"SCShareableContent failed after %d attempts: %@",
                                              MAX_SCK_START_ATTEMPTS, errDesc]];
            }
            return;
        }

        SCWindow *target = nil;
        for (SCWindow *win in content.windows) {
            if ((uint32_t)win.windowID == windowID) {
                target = win;
                break;
            }
        }

        if (!target) {
            if (attempt + 1 < MAX_SCK_START_ATTEMPTS) {
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 100 * NSEC_PER_MSEC),
                               dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
                    [strongSelf startSckForWindowID:windowID width:w height:h attempt:attempt + 1];
                });
            } else {
                [strongSelf reportErrorFatal:YES
                                     message:[NSString stringWithFormat:@"SCWindow %u not found after %d attempts",
                                              windowID, MAX_SCK_START_ATTEMPTS]];
            }
            return;
        }

        SCContentFilter *filter = [[SCContentFilter alloc] initWithDesktopIndependentWindow:target];
        SCStreamConfiguration *cfg = [[SCStreamConfiguration alloc] init];
        cfg.width = w;
        cfg.height = h;
        cfg.pixelFormat = kCVPixelFormatType_32BGRA;
        cfg.scalesToFit = NO;
        cfg.showsCursor = NO;
        cfg.capturesAudio = NO;
        cfg.queueDepth = 4;
        cfg.minimumFrameInterval = CMTimeMake(1, 120);
        cfg.colorSpaceName = kCGColorSpaceSRGB;
        if (@available(macOS 14.0, *)) {
            if ([cfg respondsToSelector:@selector(setCaptureResolution:)]) {
                cfg.captureResolution = SCCaptureResolutionBest;
            }
            if ([cfg respondsToSelector:@selector(setIgnoreShadowsSingleWindow:)]) {
                cfg.ignoreShadowsSingleWindow = YES;
            }
            if ([cfg respondsToSelector:@selector(setShouldBeOpaque:)]) {
                cfg.shouldBeOpaque = YES;
            }
        }

        if (!strongSelf.captureQueue) {
            dispatch_queue_attr_t attr = dispatch_queue_attr_make_with_qos_class(
                DISPATCH_QUEUE_SERIAL, QOS_CLASS_USER_INTERACTIVE, 0);
            strongSelf.captureQueue = dispatch_queue_create("com.bossi3dj.threehost.sck", attr);
        }

        SCStream *stream = [[SCStream alloc] initWithFilter:filter configuration:cfg delegate:strongSelf];
        NSError *addErr = nil;
        if (![stream addStreamOutput:strongSelf
                                type:SCStreamOutputTypeScreen
                  sampleHandlerQueue:strongSelf.captureQueue
                               error:&addErr]) {
            [strongSelf reportErrorFatal:YES
                                 message:[NSString stringWithFormat:@"SCStream addStreamOutput failed: %@",
                                          addErr ? addErr.localizedDescription : @"unknown"]];
            return;
        }

        [strongSelf.stateLock lock];
        if (atomic_load(&strongSelf->_stopped)) {
            [strongSelf.stateLock unlock];
            return;
        }
        strongSelf.stream = stream;
        strongSelf.framesSinceStart = 0;
        [strongSelf.stateLock unlock];

        [stream startCaptureWithCompletionHandler:^(NSError *startErr) {
            if (atomic_load(&strongSelf->_stopped)) {
                [stream stopCaptureWithCompletionHandler:^(__unused NSError *e) {}];
                return;
            }
            if (startErr) {
                [strongSelf.stateLock lock];
                if (strongSelf.stream == stream) {
                    strongSelf.stream = nil;
                }
                [strongSelf.stateLock unlock];
                [strongSelf reportErrorFatal:YES
                                     message:[NSString stringWithFormat:@"SCStream startCapture failed: %@",
                                              startErr.localizedDescription]];
            } else {
                fprintf(stderr, "syphon_bridge: SCK capture started for window %u (capture=%ux%u, scalesToFit=NO)\n",
                        windowID, w, h);
                fflush(stderr);
            }
        }];
    }];
}

- (void)stream:(SCStream *)stream didOutputSampleBuffer:(CMSampleBufferRef)sampleBuffer ofType:(SCStreamOutputType)type {
    if (atomic_load(&_stopped) || type != SCStreamOutputTypeScreen || !sampleBuffer) return;

    NSDictionary *frameInfo = nil;
    CFArrayRef attachments = CMSampleBufferGetSampleAttachmentsArray(sampleBuffer, false);
    if (attachments && CFArrayGetCount(attachments) > 0) {
        frameInfo = (__bridge NSDictionary *)CFArrayGetValueAtIndex(attachments, 0);
        NSNumber *status = frameInfo[SCStreamFrameInfoStatus];
        if (status != nil && status.integerValue != SCFrameStatusComplete) {
            self.nonCompleteCount += 1;
            return;
        }
    }

    CVImageBufferRef pixelBuffer = CMSampleBufferGetImageBuffer(sampleBuffer);
    if (!pixelBuffer) return;

    IOSurfaceRef surface = CVPixelBufferGetIOSurface(pixelBuffer);
    if (!surface) return;

    double t0 = CACurrentMediaTime() * 1000.0;
    size_t surfW = IOSurfaceGetWidth(surface);
    size_t surfH = IOSurfaceGetHeight(surface);
    if (surfW == 0 || surfH == 0) return;

    if (!self.loggedFirstSckSurface) {
        self.loggedFirstSckSurface = YES;
        double contentScale = frameInfo[SCStreamFrameInfoContentScale]
                                  ? [frameInfo[SCStreamFrameInfoContentScale] doubleValue]
                                  : 1.0;
        double scaleFactor = frameInfo[SCStreamFrameInfoScaleFactor]
                                 ? [frameInfo[SCStreamFrameInfoScaleFactor] doubleValue]
                                 : 1.0;
        fprintf(stderr, "syphon_bridge: first SCK IOSurface %zux%zu (requested %ux%u, contentScale=%.3f, scaleFactor=%.3f)\n",
                surfW, surfH, self.width, self.height, contentScale, scaleFactor);
        fflush(stderr);
        if (surfW != self.width || surfH != self.height) {
            [self reportErrorFatal:YES
                           message:[NSString stringWithFormat:@"SCK IOSurface size %zux%zu does not match requested %ux%u",
                                    surfW, surfH, self.width, self.height]];
            return;
        }
    }

    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm
                                                                                    width:surfW
                                                                                   height:surfH
                                                                                mipmapped:NO];
    desc.usage = MTLTextureUsageShaderRead;
    desc.storageMode = MTLStorageModeShared;

    id<MTLTexture> tex = [self.device newTextureWithDescriptor:desc iosurface:surface plane:0];
    if (!tex) return;

    uint64_t frameId = atomic_fetch_add(&_nextFrameId, 1) + 1;
    self.framesSinceStart += 1;
    if (self.framesSinceStart == 60 && self.restartCount > 0) {
        self.restartCount = 0;
    }

    CFRetain(sampleBuffer);
    dispatch_group_t gpuGroup = self.inflightGpuGroup;
    dispatch_group_enter(gpuGroup);

    id<MTLCommandBuffer> cmd = [self.commandQueue commandBuffer];
    // ScreenCaptureKit IOSurface is top-down (Metal coordinates); Syphon's shared IOSurface is bottom-up
    // (OpenGL convention, matching godot-syphon), so flipped=YES publishes upright.
    [self.server publishFrameTexture:tex
                     onCommandBuffer:cmd
                         imageRegion:NSMakeRect(0, 0, (CGFloat)surfW, (CGFloat)surfH)
                             flipped:YES];

    VJSyphonController *strongSelf = self;
    [cmd addCompletedHandler:^(id<MTLCommandBuffer> completed) {
        CFRelease(sampleBuffer);
        double gpuMs = (completed.GPUEndTime > completed.GPUStartTime)
                           ? (completed.GPUEndTime - completed.GPUStartTime) * 1000.0
                           : -1.0;
        if (gpuMs >= 0.0) {
            [strongSelf.callbackLock lock];
            if (!atomic_load(&strongSelf->_stopped) && strongSelf.gpuCallback) {
                strongSelf.gpuCallback(strongSelf.callbackUserData, frameId, gpuMs);
            }
            [strongSelf.callbackLock unlock];
        }
        dispatch_group_leave(gpuGroup);
    }];
    [cmd commit];

    double t1 = CACurrentMediaTime() * 1000.0;
    double publishMs = t1 - t0;

    [self.callbackLock lock];
    if (!atomic_load(&_stopped) && self.sckCallback) {
        self.sckCallback(self.callbackUserData, frameId, publishMs, t1, (uint32_t)surfW, (uint32_t)surfH, self.nonCompleteCount);
    }
    [self.callbackLock unlock];
}

- (void)stream:(SCStream *)stream didStopWithError:(NSError *)error {
    if (atomic_load(&_stopped)) return;

    [self.stateLock lock];
    if (self.stream == stream) {
        self.stream = nil;
    }
    int nextAttempt = self.restartCount + 1;
    self.restartCount = nextAttempt;
    [self.stateLock unlock];

    NSString *errDesc = error ? error.localizedDescription : @"unknown error";
    if (nextAttempt <= MAX_SCK_RESTARTS) {
        NSString *msg = [NSString stringWithFormat:@"SCStream stopped with error (restart %d/%d): %@",
                         nextAttempt, MAX_SCK_RESTARTS, errDesc];
        [self reportErrorFatal:NO message:msg];
        int64_t delayMs = (int64_t)nextAttempt * 200;
        __weak typeof(self) weakSelf = self;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, delayMs * NSEC_PER_MSEC),
                       dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
            __strong typeof(weakSelf) strongSelf = weakSelf;
            if (!strongSelf || atomic_load(&strongSelf->_stopped)) return;
            [strongSelf startSckForWindowID:strongSelf.targetWindowID
                                      width:strongSelf.width
                                     height:strongSelf.height
                                    attempt:0];
        });
    } else {
        NSString *msg = [NSString stringWithFormat:@"SCStream stopped with error and exceeded %d restarts: %@",
                         MAX_SCK_RESTARTS, errDesc];
        [self reportErrorFatal:YES message:msg];
    }
}

- (void)shutdown {
    if (atomic_exchange(&_stopped, true)) {
        return;
    }

    SCStream *streamToStop = nil;
    [self.stateLock lock];
    streamToStop = self.stream;
    self.stream = nil;
    [self.stateLock unlock];

    if (streamToStop) {
        dispatch_semaphore_t done = dispatch_semaphore_create(0);
        [streamToStop stopCaptureWithCompletionHandler:^(__unused NSError *err) {
            dispatch_semaphore_signal(done);
        }];
        dispatch_semaphore_wait(done, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC));
    }

    // Drain the serial capture queue so no sample handler or delegate callback remains active.
    if (self.captureQueue) {
        dispatch_sync(self.captureQueue, ^{});
    }

    // Wait for every in-flight Metal command buffer completion handler to finish.
    if (self.inflightGpuGroup) {
        dispatch_group_wait(self.inflightGpuGroup, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC));
    }

    // Clear all Rust callback pointers before returning so Rust can safely drop callback context.
    [self.callbackLock lock];
    self.sckCallback = NULL;
    self.gpuCallback = NULL;
    self.errorCallback = NULL;
    self.callbackUserData = NULL;
    [self.callbackLock unlock];

    if (self.server) {
        [self.server stop];
        self.server = nil;
    }
}

@end

struct SyphonHost {
    void *controller_retained;
};

SyphonHost *vj_syphon_create(
    const char *server_name,
    uint32_t width,
    uint32_t height,
    GpuCompleteCallback gpu_cb,
    void *user_data
) {
    @autoreleasepool {
        if (!server_name || server_name[0] == '\0') return NULL;
        NSString *nameStr = [NSString stringWithUTF8String:server_name];
        VJSyphonController *ctrl = [[VJSyphonController alloc] initWithName:nameStr
                                                                      width:width
                                                                     height:height
                                                                gpuCallback:gpu_cb
                                                                   userData:user_data];
        if (!ctrl) return NULL;
        SyphonHost *host = (SyphonHost *)calloc(1, sizeof(SyphonHost));
        if (!host) return NULL;
        host->controller_retained = (__bridge_retained void *)ctrl;
        return host;
    }
}

double vj_syphon_publish_rgba(
    SyphonHost *host,
    const uint8_t *rgba_bytes,
    size_t byte_len,
    uint32_t width,
    uint32_t height,
    uint64_t *out_frame_id
) {
    @autoreleasepool {
        if (!host || !host->controller_retained) return -1.0;
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        return [ctrl publishRgba:rgba_bytes length:byte_len width:width height:height outFrameId:out_frame_id];
    }
}

int vj_syphon_start_sck(
    SyphonHost *host,
    uint32_t target_window_id,
    uint32_t width,
    uint32_t height,
    SckFrameCallback frame_cb,
    SckErrorCallback error_cb,
    void *user_data
) {
    @autoreleasepool {
        if (!host || !host->controller_retained || target_window_id == 0) return -1;
        if (!CGPreflightScreenCaptureAccess()) {
            fprintf(stderr, "syphon_bridge: FATAL: Screen Recording permission not granted (CGPreflightScreenCaptureAccess=false)\n");
            fflush(stderr);
            return -2;
        }
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        [ctrl.callbackLock lock];
        ctrl.sckCallback = frame_cb;
        ctrl.errorCallback = error_cb;
        ctrl.callbackUserData = user_data;
        [ctrl.callbackLock unlock];
        ctrl.targetWindowID = target_window_id;
        [ctrl startSckForWindowID:target_window_id width:width height:height attempt:0];
        return 0;
    }
}

void vj_syphon_destroy(SyphonHost *host) {
    @autoreleasepool {
        if (!host) return;
        if (host->controller_retained) {
            VJSyphonController *ctrl = (__bridge_transfer VJSyphonController *)host->controller_retained;
            host->controller_retained = NULL;
            [ctrl shutdown];
        }
        free(host);
    }
}
