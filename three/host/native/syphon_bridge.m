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

void vj_app_set_accessory_policy(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
    }
}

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

static bool query_screen_locked_uncached(void) {
    CFDictionaryRef dict = CGSessionCopyCurrentDictionary();
    if (!dict) return false;
    CFBooleanRef locked = CFDictionaryGetValue(dict, CFSTR("CGSSessionScreenIsLocked"));
    bool result = (locked != NULL && CFGetTypeID(locked) == CFBooleanGetTypeID() && CFBooleanGetValue(locked));
    CFRelease(dict);
    return result;
}

static bool query_screen_locked(void) {
    static _Atomic double lastCheckMs = 0.0;
    static _Atomic bool cachedLocked = false;
    double now = CACurrentMediaTime() * 1000.0;
    double prev = atomic_load(&lastCheckMs);
    if (now - prev >= 1000.0 || prev == 0.0) {
        if (atomic_compare_exchange_strong(&lastCheckMs, &prev, now)) {
            bool locked = query_screen_locked_uncached();
            atomic_store(&cachedLocked, locked);
            return locked;
        }
    }
    return atomic_load(&cachedLocked);
}

static NSString * const kScaleShaderSource =
    @"#include <metal_stdlib>\n"
    @"using namespace metal;\n"
    @"struct VSOut { float4 pos [[position]]; float2 uv; };\n"
    @"vertex VSOut vj_scale_vs(uint vid [[vertex_id]]) {\n"
    @"    float2 pos[3] = { float2(-1.0, -1.0), float2(3.0, -1.0), float2(-1.0, 3.0) };\n"
    @"    float2 uv[3]  = { float2(0.0, 1.0),   float2(2.0, 1.0),  float2(0.0, -1.0) };\n"
    @"    VSOut o;\n"
    @"    o.pos = float4(pos[vid], 0.0, 1.0);\n"
    @"    o.uv = uv[vid];\n"
    @"    return o;\n"
    @"}\n"
    @"fragment float4 vj_scale_fs(VSOut in [[stage_in]], texture2d<float> tex [[texture(0)]]) {\n"
    @"    constexpr sampler s(mag_filter::linear, min_filter::linear, address::clamp_to_edge);\n"
    @"    return tex.sample(s, in.uv);\n"
    @"}\n";

static bool frame_is_offscreen(NSRect frame) {
    NSArray<NSScreen *> *screens = [NSScreen screens];
    if (screens.count == 0) return false;
    for (NSScreen *scr in screens) {
        if (NSIntersectsRect(frame, scr.frame)) {
            return false;
        }
    }
    return true;
}

static NSPoint compute_offscreen_origin(CGFloat logicalW, CGFloat logicalH, int32_t slotIndex) {
    CGFloat minX = 0.0;
    CGFloat minY = 0.0;
    NSArray<NSScreen *> *screens = [NSScreen screens];
    if (screens.count > 0) {
        minX = screens[0].frame.origin.x;
        minY = screens[0].frame.origin.y;
        for (NSScreen *scr in screens) {
            if (scr.frame.origin.x < minX) minX = scr.frame.origin.x;
            if (scr.frame.origin.y < minY) minY = scr.frame.origin.y;
        }
    }
    CGFloat offset = (CGFloat)(slotIndex > 0 ? slotIndex : 0) * (logicalW + 64.0);
    return NSMakePoint(minX - logicalW - 400.0 - offset, minY - logicalH - 400.0);
}

static void populate_window_info(NSWindow *win, NSScreen *fallbackScreen, uint32_t pixel_w, uint32_t pixel_h, VJWindowInfo *info) {
    memset(info, 0, sizeof(*info));
    if (!win) return;
    NSScreen *finalScreen = win.screen ?: fallbackScreen ?: [NSScreen mainScreen];
    fill_screen_info(finalScreen, info);

    CGFloat actualScale = win.backingScaleFactor > 0.0
                              ? win.backingScaleFactor
                              : (finalScreen && finalScreen.backingScaleFactor > 0.0 ? finalScreen.backingScaleFactor : 1.0);
    NSRect contentBounds = win.contentView ? win.contentView.bounds : [win contentRectForFrameRect:win.frame];
    NSRect backingRect = [win convertRectToBacking:contentBounds];
    NSRect frame = win.frame;

    info->scale = (double)actualScale;
    info->logical_w = (uint32_t)llround(contentBounds.size.width);
    info->logical_h = (uint32_t)llround(contentBounds.size.height);
    info->backing_w = (uint32_t)llround(backingRect.size.width);
    info->backing_h = (uint32_t)llround(backingRect.size.height);
    info->frame_x = (double)frame.origin.x;
    info->frame_y = (double)frame.origin.y;
    info->frame_w = (double)frame.size.width;
    info->frame_h = (double)frame.size.height;
    info->exact_backing = (info->backing_w == pixel_w && info->backing_h == pixel_h);
    info->display_asleep = CGDisplayIsAsleep((CGDirectDisplayID)info->display_id) != 0;
    info->screen_locked = query_screen_locked();
    info->window_visible = (win.occlusionState & NSWindowOcclusionStateVisible) != 0;
    info->window_on_active_space = win.isOnActiveSpace ? true : false;
    info->window_miniaturized = win.isMiniaturized ? true : false;
    info->window_offscreen = frame_is_offscreen(frame);
    info->window_is_visible_flag = win.isVisible ? true : false;

    NSInteger winNum = [win windowNumber];
    info->window_id = winNum > 0 ? (uint32_t)winNum : 0;
}

VJWindowInfo vj_window_query_info(void *ns_window_ptr, uint32_t pixel_w, uint32_t pixel_h) {
    VJWindowInfo info;
    memset(&info, 0, sizeof(info));
    @autoreleasepool {
        if (!ns_window_ptr) return info;
        NSWindow *win = (__bridge NSWindow *)ns_window_ptr;
        populate_window_info(win, nil, pixel_w, pixel_h, &info);
    }
    return info;
}

VJWindowInfo vj_window_apply_state(
    void *ns_window_ptr,
    uint32_t pixel_w,
    uint32_t pixel_h,
    bool require_exact_backing,
    int32_t window_state,
    int32_t slot_index
) {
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

        // Keep window strictly non-activating, mouse-transparent, and borderless.
        [win setHasShadow:NO];
        [win setBackgroundColor:[NSColor blackColor]];
        [win setIgnoresMouseEvents:YES];
        [win setHidesOnDeactivate:NO];

        BOOL invisibleMode = (window_state == VJ_WINDOW_STATE_INVISIBLE && !require_exact_backing);
        if (invisibleMode) {
            [win setOpaque:NO];
            [win setAlphaValue:0.0];
            [win setLevel:NSFloatingWindowLevel];
        } else {
            [win setOpaque:YES];
            [win setAlphaValue:1.0];
            [win setLevel:NSNormalWindowLevel];
        }

        if (win.isMiniaturized && window_state != VJ_WINDOW_STATE_MINIMIZED && window_state != VJ_WINDOW_STATE_HIDDEN) {
            [win deminiaturize:nil];
            [win orderBack:nil];
        }

        NSWindowStyleMask mask = win.styleMask;
        if (window_state == VJ_WINDOW_STATE_MINIMIZED) {
            mask |= NSWindowStyleMaskMiniaturizable;
        } else {
            mask &= ~NSWindowStyleMaskMiniaturizable;
        }
        [win setStyleMask:mask];

        NSWindowCollectionBehavior behavior =
            NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorIgnoresCycle;
        [win setCollectionBehavior:behavior];

        // Only SCK requires an exact 1920x1080 backing store; IPC uses a small unobtrusive window
        // (or a 2x2 pt alpha=0 anchor in invisible mode) while kit.js keeps 1920x1080 canvas via setSize(w, h, false).
        CGFloat logicalW = require_exact_backing ? ((CGFloat)pixel_w / scale) : (invisibleMode ? 2.0 : 64.0);
        CGFloat logicalH = require_exact_backing ? ((CGFloat)pixel_h / scale) : (invisibleMode ? 2.0 : 36.0);

        [win setMinSize:NSMakeSize(logicalW, logicalH)];
        [win setMaxSize:NSMakeSize(logicalW, logicalH)];

        NSPoint origin = NSMakePoint(0.0, 0.0);
        if (window_state == VJ_WINDOW_STATE_OFFSCREEN) {
            origin = compute_offscreen_origin(logicalW, logicalH, slot_index);
        } else if (invisibleMode && screen) {
            NSRect sf = screen.frame;
            CGFloat slotShift = (CGFloat)(slot_index > 0 ? slot_index : 0) * 4.0;
            origin = NSMakePoint(sf.origin.x + slotShift, sf.origin.y);
        } else if (screen) {
            NSRect vf = screen.visibleFrame;
            NSRect sf = screen.frame;
            if (logicalW <= vf.size.width && logicalH <= vf.size.height) {
                CGFloat slotShift = (CGFloat)(slot_index > 0 ? slot_index : 0) * (logicalW + 16.0);
                CGFloat x = vf.origin.x + 24.0 + slotShift;
                CGFloat y = vf.origin.y + 24.0;
                origin = NSMakePoint(x, y);
            } else {
                origin = sf.origin;
            }
        }

        NSRect contentRect = NSMakeRect(origin.x, origin.y, logicalW, logicalH);
        NSRect frameRect = [win frameRectForContentRect:contentRect];
        [win setFrame:frameRect display:YES];
        [win setContentSize:NSMakeSize(logicalW, logicalH)];

        // Order strictly without activating the app or taking focus (never orderFrontRegardless).
        if (window_state == VJ_WINDOW_STATE_HIDDEN) {
            [win orderOut:nil];
        } else if (window_state == VJ_WINDOW_STATE_MINIMIZED) {
            [win orderBack:nil];
            [win miniaturize:nil];
        } else {
            [win orderBack:nil];
        }

        // Re-check actual backing scale factor when exact backing is required (SCK mode).
        if (require_exact_backing && window_state != VJ_WINDOW_STATE_HIDDEN && window_state != VJ_WINDOW_STATE_MINIMIZED) {
            CGFloat actualScale = win.backingScaleFactor > 0.0 ? win.backingScaleFactor : scale;
            if (fabs(actualScale - scale) > 0.001) {
                scale = actualScale;
                logicalW = (CGFloat)pixel_w / scale;
                logicalH = (CGFloat)pixel_h / scale;
                [win setMinSize:NSMakeSize(logicalW, logicalH)];
                [win setMaxSize:NSMakeSize(logicalW, logicalH)];
                NSRect cr2 = NSMakeRect(origin.x, origin.y, logicalW, logicalH);
                [win setFrame:[win frameRectForContentRect:cr2] display:YES];
                [win setContentSize:NSMakeSize(logicalW, logicalH)];
                [win orderBack:nil];
            }
        }

        populate_window_info(win, screen, pixel_w, pixel_h, &info);
    }
    return info;
}

@interface VJSyphonController : NSObject <SCStreamOutput, SCStreamDelegate> {
@public
    _Atomic bool _stopped;
    _Atomic uint64_t _nextFrameId;
    _Atomic uint64_t _diagComplete;
    _Atomic uint64_t _diagIdle;
    _Atomic uint64_t _diagBlank;
    _Atomic uint64_t _diagSuspended;
    _Atomic uint64_t _diagStarted;
    _Atomic uint64_t _diagStopped;
    _Atomic uint64_t _diagUnknownStatus;
    _Atomic uint64_t _diagNoAttachments;
    _Atomic uint64_t _diagNilPixelBuffer;
    _Atomic uint64_t _diagNilIOSurface;
    _Atomic uint64_t _diagZeroSurfaceSize;
    _Atomic uint64_t _diagNilMTLTexture;
    _Atomic bool _windowVisible;
    _Atomic bool _windowOnActiveSpace;
    _Atomic bool _windowMiniaturized;
    _Atomic bool _sckStarted;
    _Atomic bool _sckTargetOnScreen;
    _Atomic bool _sckTargetActive;
}
@property (nonatomic, strong) id<MTLDevice> device;
@property (nonatomic, strong) id<MTLCommandQueue> commandQueue;
@property (nonatomic, strong) SyphonMetalServer *server;
@property (nonatomic, strong) NSMutableArray<id<MTLTexture>> *ringTextures;
@property (nonatomic, strong) NSMutableArray<id<MTLBuffer>> *ringBuffers;
@property (nonatomic, assign) BOOL ringUsesLinearBuffers;
@property (nonatomic, assign) uint32_t ringWidth;
@property (nonatomic, assign) uint32_t ringHeight;
@property (nonatomic, assign) uint32_t ringBytesPerRow;
@property (nonatomic, assign) MTLPixelFormat ringPixelFormat;
@property (nonatomic, strong) id<MTLRenderPipelineState> scalePipeline;
@property (nonatomic, strong) NSMutableArray<id<MTLTexture>> *scaledTextures;
@property (nonatomic, assign) NSUInteger ringIndex;
@property (nonatomic, strong) dispatch_semaphore_t ringSemaphore;
@property (nonatomic, strong) dispatch_group_t inflightGpuGroup;
@property (nonatomic, strong) NSLock *stateLock;
@property (nonatomic, strong) NSLock *callbackLock;
@property (nonatomic, assign) uint32_t width;
@property (nonatomic, assign) uint32_t height;
@property (nonatomic, assign) uint32_t targetWindowID;
@property (nonatomic, assign) CGDirectDisplayID displayID;
@property (nonatomic, weak) NSWindow *trackedWindow;
@property (nonatomic, strong) id<NSObject> occlusionObserver;
@property (nonatomic, strong) id<NSObject> spaceObserver;
@property (nonatomic, strong) id<NSObject> miniObserver;
@property (nonatomic, strong) id<NSObject> deminiObserver;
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
@property (nonatomic, assign) BOOL sckModeActive;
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
    atomic_init(&_diagComplete, 0);
    atomic_init(&_diagIdle, 0);
    atomic_init(&_diagBlank, 0);
    atomic_init(&_diagSuspended, 0);
    atomic_init(&_diagStarted, 0);
    atomic_init(&_diagStopped, 0);
    atomic_init(&_diagUnknownStatus, 0);
    atomic_init(&_diagNoAttachments, 0);
    atomic_init(&_diagNilPixelBuffer, 0);
    atomic_init(&_diagNilIOSurface, 0);
    atomic_init(&_diagZeroSurfaceSize, 0);
    atomic_init(&_diagNilMTLTexture, 0);
    atomic_init(&_windowVisible, true);
    atomic_init(&_windowOnActiveSpace, true);
    atomic_init(&_windowMiniaturized, false);
    atomic_init(&_sckStarted, false);
    atomic_init(&_sckTargetOnScreen, false);
    atomic_init(&_sckTargetActive, false);

    _stateLock = [[NSLock alloc] init];
    _callbackLock = [[NSLock alloc] init];
    _inflightGpuGroup = dispatch_group_create();
    _gpuCallback = gpuCb;
    _callbackUserData = userData;
    _displayID = CGMainDisplayID();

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
    _ringBuffers = [NSMutableArray arrayWithCapacity:RING_SLOTS];
    _ringUsesLinearBuffers = NO;
    _ringWidth = 0;
    _ringHeight = 0;
    _ringBytesPerRow = 0;
    _ringPixelFormat = MTLPixelFormatInvalid;
    if (![self ensureUploadRingLockedForWidth:w height:h bytesPerRow:w * 4 pixelFormat:MTLPixelFormatRGBA8Unorm]) {
        return nil;
    }
    return self;
}

- (BOOL)ensureUploadRingLockedForWidth:(uint32_t)w
                                height:(uint32_t)h
                           bytesPerRow:(uint32_t)bpr
                           pixelFormat:(MTLPixelFormat)fmt {
    if (self.ringTextures.count == RING_SLOTS &&
        self.ringWidth == w &&
        self.ringHeight == h &&
        self.ringBytesPerRow == bpr &&
        self.ringPixelFormat == fmt) {
        return YES;
    }
    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt
                                                                                    width:w
                                                                                   height:h
                                                                                mipmapped:NO];
    desc.storageMode = MTLStorageModeShared;
    desc.usage = MTLTextureUsageShaderRead;

    NSUInteger minAlign = [self.device minimumLinearTextureAlignmentForPixelFormat:fmt];
    BOOL canLinear = (minAlign > 0 && (bpr % minAlign) == 0);
    size_t bufLen = (size_t)bpr * (size_t)h;

    if (canLinear) {
        NSMutableArray<id<MTLBuffer>> *bufs = [NSMutableArray arrayWithCapacity:RING_SLOTS];
        NSMutableArray<id<MTLTexture>> *texs = [NSMutableArray arrayWithCapacity:RING_SLOTS];
        BOOL ok = YES;
        for (int i = 0; i < RING_SLOTS; i++) {
            id<MTLBuffer> buf = [self.device newBufferWithLength:bufLen options:MTLResourceStorageModeShared];
            id<MTLTexture> tex = buf ? [buf newTextureWithDescriptor:desc offset:0 bytesPerRow:bpr] : nil;
            if (!buf || !tex) {
                ok = NO;
                break;
            }
            [bufs addObject:buf];
            [texs addObject:tex];
        }
        if (ok) {
            self.ringBuffers = bufs;
            self.ringTextures = texs;
            self.ringUsesLinearBuffers = YES;
            self.ringWidth = w;
            self.ringHeight = h;
            self.ringBytesPerRow = bpr;
            self.ringPixelFormat = fmt;
            return YES;
        }
    }

    NSMutableArray<id<MTLTexture>> *fresh = [NSMutableArray arrayWithCapacity:RING_SLOTS];
    for (int i = 0; i < RING_SLOTS; i++) {
        id<MTLTexture> tex = [self.device newTextureWithDescriptor:desc];
        if (!tex) {
            fprintf(stderr, "syphon_bridge: failed creating upload ring texture %d (%ux%u fmt=%lu)\n",
                    i, w, h, (unsigned long)fmt);
            return NO;
        }
        [fresh addObject:tex];
    }
    self.ringBuffers = [NSMutableArray array];
    self.ringTextures = fresh;
    self.ringUsesLinearBuffers = NO;
    self.ringWidth = w;
    self.ringHeight = h;
    self.ringBytesPerRow = bpr;
    self.ringPixelFormat = fmt;
    return YES;
}

- (BOOL)ensureScalePipelineLocked {
    if (self.scalePipeline && self.scaledTextures.count == RING_SLOTS) {
        return YES;
    }
    NSError *err = nil;
    id<MTLLibrary> lib = [self.device newLibraryWithSource:kScaleShaderSource options:nil error:&err];
    if (!lib) {
        fprintf(stderr, "syphon_bridge: Metal scale shader compile failed: %s\n",
                err ? err.localizedDescription.UTF8String : "unknown");
        return NO;
    }
    id<MTLFunction> vs = [lib newFunctionWithName:@"vj_scale_vs"];
    id<MTLFunction> fs = [lib newFunctionWithName:@"vj_scale_fs"];
    if (!vs || !fs) {
        fprintf(stderr, "syphon_bridge: Metal scale shader entrypoints missing\n");
        return NO;
    }
    MTLRenderPipelineDescriptor *pdesc = [[MTLRenderPipelineDescriptor alloc] init];
    pdesc.vertexFunction = vs;
    pdesc.fragmentFunction = fs;
    pdesc.colorAttachments[0].pixelFormat = MTLPixelFormatBGRA8Unorm;
    id<MTLRenderPipelineState> pipe = [self.device newRenderPipelineStateWithDescriptor:pdesc error:&err];
    if (!pipe) {
        fprintf(stderr, "syphon_bridge: Metal scale pipeline failed: %s\n",
                err ? err.localizedDescription.UTF8String : "unknown");
        return NO;
    }
    NSMutableArray<id<MTLTexture>> *scaled = [NSMutableArray arrayWithCapacity:RING_SLOTS];
    MTLTextureDescriptor *tdesc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm
                                                                                     width:self.width
                                                                                    height:self.height
                                                                                 mipmapped:NO];
    tdesc.storageMode = MTLStorageModePrivate;
    tdesc.usage = MTLTextureUsageShaderRead | MTLTextureUsageRenderTarget;
    for (int i = 0; i < RING_SLOTS; i++) {
        id<MTLTexture> tex = [self.device newTextureWithDescriptor:tdesc];
        if (!tex) {
            fprintf(stderr, "syphon_bridge: failed creating scaled destination texture %d\n", i);
            return NO;
        }
        [scaled addObject:tex];
    }
    self.scalePipeline = pipe;
    self.scaledTextures = scaled;
    return YES;
}

- (void)setWindow:(NSWindow *)win displayId:(uint32_t)displayId {
    self.trackedWindow = win;
    if (displayId != 0) {
        self.displayID = (CGDirectDisplayID)displayId;
    }
    if (!win) return;
    if (self.occlusionObserver) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.occlusionObserver];
        self.occlusionObserver = nil;
    }
    if (self.spaceObserver) {
        [[[NSWorkspace sharedWorkspace] notificationCenter] removeObserver:self.spaceObserver];
        self.spaceObserver = nil;
    }
    if (self.miniObserver) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.miniObserver];
        self.miniObserver = nil;
    }
    if (self.deminiObserver) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.deminiObserver];
        self.deminiObserver = nil;
    }
    atomic_store(&_windowVisible, (win.occlusionState & NSWindowOcclusionStateVisible) != 0);
    atomic_store(&_windowOnActiveSpace, win.isOnActiveSpace ? true : false);
    atomic_store(&_windowMiniaturized, win.isMiniaturized ? true : false);

    __weak typeof(self) weakSelf = self;
    self.occlusionObserver = [[NSNotificationCenter defaultCenter]
        addObserverForName:NSWindowDidChangeOcclusionStateNotification
                    object:win
                     queue:[NSOperationQueue mainQueue]
                usingBlock:^(__unused NSNotification *note) {
        __strong typeof(weakSelf) s = weakSelf;
        NSWindow *w = s.trackedWindow;
        if (!s || !w) return;
        bool vis = (w.occlusionState & NSWindowOcclusionStateVisible) != 0;
        bool onSpace = w.isOnActiveSpace ? true : false;
        atomic_store(&s->_windowVisible, vis);
        atomic_store(&s->_windowOnActiveSpace, onSpace);
        atomic_store(&s->_windowMiniaturized, w.isMiniaturized ? true : false);
        if (s.sckModeActive) {
            fprintf(stderr, "syphon_bridge: window state changed visible=%d onActiveSpace=%d displayAsleep=%d screenLocked=%d\n",
                    vis ? 1 : 0, onSpace ? 1 : 0,
                    CGDisplayIsAsleep(s.displayID) ? 1 : 0,
                    query_screen_locked() ? 1 : 0);
            fflush(stderr);
        }
    }];
    self.miniObserver = [[NSNotificationCenter defaultCenter]
        addObserverForName:NSWindowDidMiniaturizeNotification
                    object:win
                     queue:[NSOperationQueue mainQueue]
                usingBlock:^(__unused NSNotification *note) {
        __strong typeof(weakSelf) s = weakSelf;
        if (!s) return;
        atomic_store(&s->_windowMiniaturized, true);
        atomic_store(&s->_windowVisible, false);
    }];
    self.deminiObserver = [[NSNotificationCenter defaultCenter]
        addObserverForName:NSWindowDidDeminiaturizeNotification
                    object:win
                     queue:[NSOperationQueue mainQueue]
                usingBlock:^(__unused NSNotification *note) {
        __strong typeof(weakSelf) s = weakSelf;
        if (!s) return;
        atomic_store(&s->_windowMiniaturized, false);
    }];
    self.spaceObserver = [[[NSWorkspace sharedWorkspace] notificationCenter]
        addObserverForName:NSWorkspaceActiveSpaceDidChangeNotification
                    object:nil
                     queue:[NSOperationQueue mainQueue]
                usingBlock:^(__unused NSNotification *note) {
        __strong typeof(weakSelf) s = weakSelf;
        NSWindow *w = s.trackedWindow;
        if (!s || !w) return;
        atomic_store(&s->_windowVisible, (w.occlusionState & NSWindowOcclusionStateVisible) != 0);
        atomic_store(&s->_windowOnActiveSpace, w.isOnActiveSpace ? true : false);
    }];
}

- (VJSckDiag)sckDiagSnapshot {
    VJSckDiag d;
    memset(&d, 0, sizeof(d));
    d.complete = atomic_load(&_diagComplete);
    d.idle = atomic_load(&_diagIdle);
    d.blank = atomic_load(&_diagBlank);
    d.suspended = atomic_load(&_diagSuspended);
    d.started = atomic_load(&_diagStarted);
    d.stopped = atomic_load(&_diagStopped);
    d.unknown_status = atomic_load(&_diagUnknownStatus);
    d.no_attachments = atomic_load(&_diagNoAttachments);
    d.nil_pixel_buffer = atomic_load(&_diagNilPixelBuffer);
    d.nil_io_surface = atomic_load(&_diagNilIOSurface);
    d.zero_surface_size = atomic_load(&_diagZeroSurfaceSize);
    d.nil_mtl_texture = atomic_load(&_diagNilMTLTexture);
    d.display_asleep = CGDisplayIsAsleep(self.displayID) != 0;
    d.screen_locked = query_screen_locked();
    d.window_visible = atomic_load(&_windowVisible);
    d.window_on_active_space = atomic_load(&_windowOnActiveSpace);
    d.window_miniaturized = atomic_load(&_windowMiniaturized);
    d.sck_started = atomic_load(&_sckStarted);
    d.sck_target_on_screen = atomic_load(&_sckTargetOnScreen);
    d.sck_target_active = atomic_load(&_sckTargetActive);
    return d;
}

- (void)logSckDiagWithTag:(const char *)tag {
    VJSckDiag d = [self sckDiagSnapshot];
    fprintf(stderr,
            "syphon_bridge: sck_diag[%s] complete=%llu idle=%llu blank=%llu suspended=%llu started=%llu stopped=%llu "
            "unknown=%llu no_attach=%llu nil_px=%llu nil_surf=%llu zero_sz=%llu nil_tex=%llu "
            "display_asleep=%d screen_locked=%d win_visible=%d on_active_space=%d sck_started=%d target_on_screen=%d target_active=%d\n",
            tag,
            (unsigned long long)d.complete,
            (unsigned long long)d.idle,
            (unsigned long long)d.blank,
            (unsigned long long)d.suspended,
            (unsigned long long)d.started,
            (unsigned long long)d.stopped,
            (unsigned long long)d.unknown_status,
            (unsigned long long)d.no_attachments,
            (unsigned long long)d.nil_pixel_buffer,
            (unsigned long long)d.nil_io_surface,
            (unsigned long long)d.zero_surface_size,
            (unsigned long long)d.nil_mtl_texture,
            d.display_asleep ? 1 : 0,
            d.screen_locked ? 1 : 0,
            d.window_visible ? 1 : 0,
            d.window_on_active_space ? 1 : 0,
            d.sck_started ? 1 : 0,
            d.sck_target_on_screen ? 1 : 0,
            d.sck_target_active ? 1 : 0);
    fflush(stderr);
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

- (double)publishFrame:(const uint8_t *)bytes
                length:(size_t)len
              srcWidth:(uint32_t)srcW
             srcHeight:(uint32_t)srcH
           bytesPerRow:(uint32_t)bytesPerRow
           pixelFormat:(int32_t)pixelFormat
               flipped:(bool)flipped
            outFrameId:(uint64_t *)outFrameId {
    if (atomic_load(&_stopped) || !bytes) return -1.0;
    if (srcW == 0 || srcH == 0) return -1.0;
    if (bytesPerRow < srcW * 4 || (bytesPerRow % 4) != 0) return -1.0;
    size_t expected = (size_t)bytesPerRow * (size_t)srcH;
    if (len != expected) return -1.0;

    MTLPixelFormat mtlFmt;
    if (pixelFormat == VJ_PIXEL_FORMAT_RGBA8) {
        mtlFmt = MTLPixelFormatRGBA8Unorm;
    } else if (pixelFormat == VJ_PIXEL_FORMAT_BGRA8) {
        mtlFmt = MTLPixelFormatBGRA8Unorm;
    } else {
        return -1.0;
    }

    dispatch_time_t waitTime = dispatch_time(DISPATCH_TIME_NOW, 200 * NSEC_PER_MSEC);
    if (dispatch_semaphore_wait(self.ringSemaphore, waitTime) != 0) {
        return -1.0;
    }
    if (atomic_load(&_stopped)) {
        dispatch_semaphore_signal(self.ringSemaphore);
        return -1.0;
    }

    double t0 = CACurrentMediaTime() * 1000.0;
    BOOL needsScale = (srcW != self.width || srcH != self.height);
    id<MTLTexture> tex = nil;
    id<MTLBuffer> linBuf = nil;
    BOOL usesLinear = NO;
    id<MTLTexture> scaledTex = nil;
    id<MTLRenderPipelineState> pipe = nil;

    [self.stateLock lock];
    if (![self ensureUploadRingLockedForWidth:srcW height:srcH bytesPerRow:bytesPerRow pixelFormat:mtlFmt]) {
        [self.stateLock unlock];
        dispatch_semaphore_signal(self.ringSemaphore);
        return -1.0;
    }
    if (needsScale && ![self ensureScalePipelineLocked]) {
        [self.stateLock unlock];
        dispatch_semaphore_signal(self.ringSemaphore);
        return -1.0;
    }
    NSUInteger slot = self.ringIndex % RING_SLOTS;
    self.ringIndex = (self.ringIndex + 1) % RING_SLOTS;
    tex = self.ringTextures[slot];
    usesLinear = self.ringUsesLinearBuffers;
    if (usesLinear && slot < self.ringBuffers.count) {
        linBuf = self.ringBuffers[slot];
    }
    if (needsScale) {
        scaledTex = self.scaledTextures[slot];
        pipe = self.scalePipeline;
    }
    [self.stateLock unlock];

    if (usesLinear && linBuf) {
        memcpy(linBuf.contents, bytes, len);
    } else {
        MTLRegion region = MTLRegionMake2D(0, 0, srcW, srcH);
        [tex replaceRegion:region mipmapLevel:0 withBytes:bytes bytesPerRow:(NSUInteger)bytesPerRow];
    }

    uint64_t frameId = atomic_fetch_add(&_nextFrameId, 1) + 1;
    if (outFrameId) *outFrameId = frameId;

    id<MTLCommandBuffer> cmd = [self.commandQueue commandBuffer];
    id<MTLTexture> publishTex = tex;
    if (needsScale) {
        MTLRenderPassDescriptor *rpd = [MTLRenderPassDescriptor renderPassDescriptor];
        rpd.colorAttachments[0].texture = scaledTex;
        rpd.colorAttachments[0].loadAction = MTLLoadActionDontCare;
        rpd.colorAttachments[0].storeAction = MTLStoreActionStore;
        id<MTLRenderCommandEncoder> enc = [cmd renderCommandEncoderWithDescriptor:rpd];
        [enc setViewport:(MTLViewport){0.0, 0.0, (double)self.width, (double)self.height, 0.0, 1.0}];
        [enc setRenderPipelineState:pipe];
        [enc setFragmentTexture:tex atIndex:0];
        [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
        [enc endEncoding];
        publishTex = scaledTex;
    }

    // Syphon's shared IOSurface uses OpenGL bottom-up convention.
    // Bottom-up WebGL2 readPixels -> flipped=NO; top-down WebGPU copyTextureToBuffer -> flipped=YES.
    [self.server publishFrameTexture:publishTex
                     onCommandBuffer:cmd
                         imageRegion:NSMakeRect(0, 0, self.width, self.height)
                             flipped:(flipped ? YES : NO)];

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

- (double)publishRgba:(const uint8_t *)bytes
               length:(size_t)len
                width:(uint32_t)w
               height:(uint32_t)h
           outFrameId:(uint64_t *)outFrameId {
    return [self publishFrame:bytes
                       length:len
                     srcWidth:w
                    srcHeight:h
                  bytesPerRow:w * 4
                  pixelFormat:VJ_PIXEL_FORMAT_RGBA8
                      flipped:false
                   outFrameId:outFrameId];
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

        BOOL targetOnScreen = target.isOnScreen;
        BOOL targetActive = NO;
        if (@available(macOS 13.1, *)) {
            if ([target respondsToSelector:@selector(isActive)]) {
                targetActive = target.isActive;
            }
        }
        atomic_store(&strongSelf->_sckTargetOnScreen, targetOnScreen ? true : false);
        atomic_store(&strongSelf->_sckTargetActive, targetActive ? true : false);
        fprintf(stderr,
                "syphon_bridge: SCWindow %u found frame=(%.0f,%.0f,%.0fx%.0f) layer=%ld onScreen=%d active=%d displayAsleep=%d screenLocked=%d\n",
                windowID,
                target.frame.origin.x, target.frame.origin.y,
                target.frame.size.width, target.frame.size.height,
                (long)target.windowLayer,
                targetOnScreen ? 1 : 0,
                targetActive ? 1 : 0,
                CGDisplayIsAsleep(strongSelf.displayID) ? 1 : 0,
                query_screen_locked() ? 1 : 0);
        fflush(stderr);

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
                atomic_store(&strongSelf->_sckStarted, true);
                fprintf(stderr, "syphon_bridge: SCK capture started for window %u (capture=%ux%u, scalesToFit=NO)\n",
                        windowID, w, h);
                fflush(stderr);
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC),
                               dispatch_get_global_queue(QOS_CLASS_UTILITY, 0), ^{
                    if (!atomic_load(&strongSelf->_stopped) && atomic_load(&strongSelf->_diagComplete) == 0) {
                        [strongSelf logSckDiagWithTag:"2s_no_frames"];
                    }
                });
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
        if (status != nil) {
            NSInteger st = status.integerValue;
            if (st != SCFrameStatusComplete) {
                self.nonCompleteCount += 1;
                switch (st) {
                    case SCFrameStatusIdle:
                        atomic_fetch_add(&_diagIdle, 1);
                        break;
                    case SCFrameStatusBlank:
                        if (atomic_fetch_add(&_diagBlank, 1) == 0) {
                            fprintf(stderr, "syphon_bridge: SCK received SCFrameStatusBlank\n");
                            fflush(stderr);
                        }
                        break;
                    case SCFrameStatusSuspended:
                        if (atomic_fetch_add(&_diagSuspended, 1) == 0) {
                            fprintf(stderr, "syphon_bridge: SCK received SCFrameStatusSuspended\n");
                            fflush(stderr);
                        }
                        break;
                    case SCFrameStatusStarted:
                        atomic_fetch_add(&_diagStarted, 1);
                        break;
                    case SCFrameStatusStopped:
                        if (atomic_fetch_add(&_diagStopped, 1) == 0) {
                            fprintf(stderr, "syphon_bridge: SCK received SCFrameStatusStopped\n");
                            fflush(stderr);
                        }
                        break;
                    default:
                        if (atomic_fetch_add(&_diagUnknownStatus, 1) == 0) {
                            fprintf(stderr, "syphon_bridge: SCK received unknown SCFrameStatus=%ld\n", (long)st);
                            fflush(stderr);
                        }
                        break;
                }
                return;
            }
            atomic_fetch_add(&_diagComplete, 1);
        }
    } else {
        atomic_fetch_add(&_diagNoAttachments, 1);
    }

    CVImageBufferRef pixelBuffer = CMSampleBufferGetImageBuffer(sampleBuffer);
    if (!pixelBuffer) {
        if (atomic_fetch_add(&_diagNilPixelBuffer, 1) == 0) {
            fprintf(stderr, "syphon_bridge: SCK CMSampleBufferGetImageBuffer returned nil\n");
            fflush(stderr);
        }
        return;
    }

    IOSurfaceRef surface = CVPixelBufferGetIOSurface(pixelBuffer);
    if (!surface) {
        if (atomic_fetch_add(&_diagNilIOSurface, 1) == 0) {
            fprintf(stderr, "syphon_bridge: SCK CVPixelBufferGetIOSurface returned nil\n");
            fflush(stderr);
        }
        return;
    }

    double t0 = CACurrentMediaTime() * 1000.0;
    size_t surfW = IOSurfaceGetWidth(surface);
    size_t surfH = IOSurfaceGetHeight(surface);
    if (surfW == 0 || surfH == 0) {
        if (atomic_fetch_add(&_diagZeroSurfaceSize, 1) == 0) {
            fprintf(stderr, "syphon_bridge: SCK IOSurface has zero size (%zux%zu)\n", surfW, surfH);
            fflush(stderr);
        }
        return;
    }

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
    if (!tex) {
        if (atomic_fetch_add(&_diagNilMTLTexture, 1) == 0) {
            fprintf(stderr, "syphon_bridge: SCK newTextureWithDescriptor:iosurface: returned nil\n");
            fflush(stderr);
        }
        return;
    }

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

- (void)stopSckOnly {
    self.sckModeActive = NO;
    atomic_store(&_sckStarted, false);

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

    if (self.captureQueue) {
        dispatch_sync(self.captureQueue, ^{});
    }

    [self.callbackLock lock];
    self.sckCallback = NULL;
    self.errorCallback = NULL;
    [self.callbackLock unlock];
}

- (void)resetSckDiagnostics {
    atomic_store(&_diagComplete, 0);
    atomic_store(&_diagIdle, 0);
    atomic_store(&_diagBlank, 0);
    atomic_store(&_diagSuspended, 0);
    atomic_store(&_diagStarted, 0);
    atomic_store(&_diagStopped, 0);
    atomic_store(&_diagUnknownStatus, 0);
    atomic_store(&_diagNoAttachments, 0);
    atomic_store(&_diagNilPixelBuffer, 0);
    atomic_store(&_diagNilIOSurface, 0);
    atomic_store(&_diagZeroSurfaceSize, 0);
    atomic_store(&_diagNilMTLTexture, 0);
    atomic_store(&_sckStarted, false);
    atomic_store(&_sckTargetOnScreen, false);
    atomic_store(&_sckTargetActive, false);
    self.nonCompleteCount = 0;
    self.restartCount = 0;
    self.framesSinceStart = 0;
    self.loggedFirstSckSurface = NO;
}

- (NSString *)serverUUID {
    if (!self.server) return @"";
    NSDictionary *desc = self.server.serverDescription;
    id uuid = desc[SyphonServerDescriptionUUIDKey];
    return [uuid isKindOfClass:[NSString class]] ? (NSString *)uuid : @"";
}

- (void)shutdown {
    if (atomic_exchange(&_stopped, true)) {
        return;
    }

    if (self.sckModeActive) {
        [self logSckDiagWithTag:"shutdown"];
    }

    if (self.occlusionObserver) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.occlusionObserver];
        self.occlusionObserver = nil;
    }
    if (self.spaceObserver) {
        [[[NSWorkspace sharedWorkspace] notificationCenter] removeObserver:self.spaceObserver];
        self.spaceObserver = nil;
    }
    if (self.miniObserver) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.miniObserver];
        self.miniObserver = nil;
    }
    if (self.deminiObserver) {
        [[NSNotificationCenter defaultCenter] removeObserver:self.deminiObserver];
        self.deminiObserver = nil;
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

void vj_syphon_get_uuid(SyphonHost *host, char *buf, size_t buf_len) {
    if (!buf || buf_len == 0) return;
    buf[0] = '\0';
    @autoreleasepool {
        if (!host || !host->controller_retained) return;
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        NSString *uuid = [ctrl serverUUID];
        if (uuid.length > 0) {
            snprintf(buf, buf_len, "%s", uuid.UTF8String);
        }
    }
}

void vj_syphon_set_window(SyphonHost *host, void *ns_window_ptr, uint32_t display_id) {
    @autoreleasepool {
        if (!host || !host->controller_retained || !ns_window_ptr) return;
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        NSWindow *win = (__bridge NSWindow *)ns_window_ptr;
        [ctrl setWindow:win displayId:display_id];
    }
}

VJSckDiag vj_syphon_get_sck_diag(SyphonHost *host) {
    VJSckDiag empty;
    memset(&empty, 0, sizeof(empty));
    @autoreleasepool {
        if (!host || !host->controller_retained) return empty;
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        return [ctrl sckDiagSnapshot];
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

double vj_syphon_publish_frame(
    SyphonHost *host,
    const uint8_t *bytes,
    size_t byte_len,
    uint32_t src_width,
    uint32_t src_height,
    uint32_t bytes_per_row,
    int32_t pixel_format,
    bool flipped,
    uint64_t *out_frame_id
) {
    @autoreleasepool {
        if (!host || !host->controller_retained) return -1.0;
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        return [ctrl publishFrame:bytes
                           length:byte_len
                         srcWidth:src_width
                        srcHeight:src_height
                      bytesPerRow:bytes_per_row
                      pixelFormat:pixel_format
                          flipped:flipped
                       outFrameId:out_frame_id];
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
        [ctrl stopSckOnly];
        [ctrl resetSckDiagnostics];
        ctrl.sckModeActive = YES;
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

void vj_syphon_stop_sck(SyphonHost *host) {
    @autoreleasepool {
        if (!host || !host->controller_retained) return;
        VJSyphonController *ctrl = (__bridge VJSyphonController *)host->controller_retained;
        [ctrl stopSckOnly];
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
