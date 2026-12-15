// Direct SyphonMetalClient texture inspector for raw published alpha and IOSurface color space.
// Complements syphon_probe.m (which hardcodes alpha=255 before writing PNGs) without editing it.
//
// Usage:
//   syphon_alpha_check --server NAME [--app APP] [--timeout SECS]
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <IOSurface/IOSurface.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>
#import <Syphon/Syphon.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static double now_ms(void) {
    return CACurrentMediaTime() * 1000.0;
}

static void pump_runloop(double seconds) {
    NSDate *until = [NSDate dateWithTimeIntervalSinceNow:seconds];
    [[NSRunLoop currentRunLoop] runUntilDate:until];
}

static NSDictionary *find_server(NSString *name, NSString *app, double timeout_s) {
    SyphonServerDirectory *dir = [SyphonServerDirectory sharedDirectory];
    double deadline = now_ms() + timeout_s * 1000.0;
    while (now_ms() < deadline) {
        pump_runloop(0.05);
        for (NSDictionary *desc in dir.servers) {
            NSString *sn = desc[SyphonServerDescriptionNameKey] ?: @"";
            NSString *an = desc[SyphonServerDescriptionAppNameKey] ?: @"";
            BOOL nameOk = (!name || name.length == 0 || [sn isEqualToString:name]);
            BOOL appOk = (!app || app.length == 0 || [an isEqualToString:app]);
            if (nameOk && appOk) return desc;
        }
    }
    return nil;
}

static NSString *pixel_format_name(MTLPixelFormat fmt) {
    switch (fmt) {
        case MTLPixelFormatBGRA8Unorm: return @"BGRA8Unorm";
        case MTLPixelFormatBGRA8Unorm_sRGB: return @"BGRA8Unorm_sRGB";
        case MTLPixelFormatRGBA8Unorm: return @"RGBA8Unorm";
        case MTLPixelFormatRGBA8Unorm_sRGB: return @"RGBA8Unorm_sRGB";
        case MTLPixelFormatRGBA16Float: return @"RGBA16Float";
        default: return [NSString stringWithFormat:@"MTLPixelFormat(%lu)", (unsigned long)fmt];
    }
}

static BOOL read_full_texture(
    id<MTLDevice> device,
    id<MTLCommandQueue> queue,
    id<MTLTexture> tex,
    uint8_t *dst
) {
    NSUInteger w = tex.width;
    NSUInteger h = tex.height;
    if (w == 0 || h == 0) return NO;
    if (tex.storageMode == MTLStorageModeShared) {
        [tex getBytes:dst bytesPerRow:w * 4 fromRegion:MTLRegionMake2D(0, 0, w, h) mipmapLevel:0];
        return YES;
    }
    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:tex.pixelFormat
                                                                                    width:w
                                                                                   height:h
                                                                                mipmapped:NO];
    desc.storageMode = MTLStorageModeShared;
    desc.usage = MTLTextureUsageShaderRead;
    id<MTLTexture> staging = [device newTextureWithDescriptor:desc];
    if (!staging) return NO;
    id<MTLCommandBuffer> cmd = [queue commandBuffer];
    id<MTLBlitCommandEncoder> blit = [cmd blitCommandEncoder];
    [blit copyFromTexture:tex
              sourceSlice:0
              sourceLevel:0
             sourceOrigin:MTLOriginMake(0, 0, 0)
               sourceSize:MTLSizeMake(w, h, 1)
                toTexture:staging
         destinationSlice:0
         destinationLevel:0
        destinationOrigin:MTLOriginMake(0, 0, 0)];
    [blit endEncoding];
    [cmd commit];
    [cmd waitUntilCompleted];
    [staging getBytes:dst bytesPerRow:w * 4 fromRegion:MTLRegionMake2D(0, 0, w, h) mipmapLevel:0];
    return YES;
}

static NSString *describe_iosurface_colorspace(IOSurfaceRef surf) {
    if (!surf) return @"none";
    CFTypeRef csVal = IOSurfaceCopyValue(surf, CFSTR("IOSurfaceColorSpace"));
    if (!csVal) {
        return @"untagged";
    }
    NSString *desc = @"unknown";
    if (CFGetTypeID(csVal) == CFStringGetTypeID()) {
        desc = [NSString stringWithString:(__bridge NSString *)csVal];
    } else if (CFGetTypeID(csVal) == CFDataGetTypeID()) {
        CGColorSpaceRef cgcs = CGColorSpaceCreateWithICCData((CFDataRef)csVal);
        if (cgcs) {
            CFStringRef name = CGColorSpaceCopyName(cgcs);
            if (name) {
                desc = [NSString stringWithFormat:@"ICC:%@", (__bridge NSString *)name];
                CFRelease(name);
            } else {
                desc = [NSString stringWithFormat:@"ICC(%zu bytes)", (size_t)CFDataGetLength((CFDataRef)csVal)];
            }
            CGColorSpaceRelease(cgcs);
        } else {
            desc = [NSString stringWithFormat:@"CFData(%zu bytes)", (size_t)CFDataGetLength((CFDataRef)csVal)];
        }
    } else {
        CFStringRef cfDesc = CFCopyDescription(csVal);
        if (cfDesc) {
            desc = [NSString stringWithString:(__bridge NSString *)cfDesc];
            CFRelease(cfDesc);
        }
    }
    CFRelease(csVal);
    return desc;
}

static NSArray *patch_raw_rgba(
    const uint8_t *rawBottomUp,
    NSUInteger w,
    NSUInteger h,
    BOOL bgra,
    NSUInteger x0,
    NSUInteger y0,
    NSUInteger x1,
    NSUInteger y1
) {
    double sr = 0, sg = 0, sb = 0, sa = 0;
    size_t cnt = 0;
    if (x1 > w) x1 = w;
    if (y1 > h) y1 = h;
    for (NSUInteger y = y0; y < y1; y += 2) {
        // Syphon IOSurface rows are bottom-up; convert top-down y to raw row index.
        NSUInteger rawY = h - 1 - y;
        const uint8_t *row = rawBottomUp + rawY * w * 4;
        for (NSUInteger x = x0; x < x1; x += 2) {
            uint8_t c0 = row[x * 4 + 0];
            uint8_t c1 = row[x * 4 + 1];
            uint8_t c2 = row[x * 4 + 2];
            uint8_t a  = row[x * 4 + 3];
            sr += bgra ? c2 : c0;
            sg += c1;
            sb += bgra ? c0 : c2;
            sa += a;
            cnt++;
        }
    }
    if (cnt == 0) return @[@0, @0, @0, @0];
    return @[
        @(round((sr / cnt) * 100.0) / 100.0),
        @(round((sg / cnt) * 100.0) / 100.0),
        @(round((sb / cnt) * 100.0) / 100.0),
        @(round((sa / cnt) * 100.0) / 100.0),
    ];
}

int main(int argc, const char **argv) {
    NSString *serverName = nil;
    NSString *appName = nil;
    double timeoutS = 6.0;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--server") == 0 && i + 1 < argc) {
            serverName = [NSString stringWithUTF8String:argv[++i]];
        } else if (strcmp(argv[i], "--app") == 0 && i + 1 < argc) {
            appName = [NSString stringWithUTF8String:argv[++i]];
        } else if (strcmp(argv[i], "--timeout") == 0 && i + 1 < argc) {
            timeoutS = atof(argv[++i]);
        }
    }
    if (!serverName) {
        fprintf(stderr, "Usage: syphon_alpha_check --server NAME [--app APP] [--timeout SECS]\n");
        return 2;
    }

    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> queue = [device newCommandQueue];
        NSDictionary *desc = find_server(serverName, appName, timeoutS);
        if (!desc) {
            fprintf(stderr, "syphon_alpha_check: server not found: %s\n", serverName.UTF8String);
            return 1;
        }

        NSLock *lock = [[NSLock alloc] init];
        __block id<MTLTexture> captured = nil;
        SyphonMetalClient *client = [[SyphonMetalClient alloc]
            initWithServerDescription:desc
                               device:device
                              options:nil
                      newFrameHandler:^(SyphonMetalClient *c) {
            [lock lock];
            if (!captured) {
                captured = [c newFrameImage];
            }
            [lock unlock];
        }];
        if (!client || !client.isValid) {
            fprintf(stderr, "syphon_alpha_check: invalid SyphonMetalClient\n");
            return 1;
        }
        double deadline = now_ms() + timeoutS * 1000.0;
        while (now_ms() < deadline) {
            pump_runloop(0.02);
            [lock lock];
            BOOL done = (captured != nil);
            [lock unlock];
            if (done) break;
        }
        // Small settle before stop avoids SyphonClientConnectionManager stopBase race.
        pump_runloop(0.03);
        [client stop];
        if (!captured) {
            fprintf(stderr, "syphon_alpha_check: timed out waiting for frame\n");
            return 1;
        }

        NSUInteger w = captured.width;
        NSUInteger h = captured.height;
        BOOL bgra = (captured.pixelFormat == MTLPixelFormatBGRA8Unorm ||
                     captured.pixelFormat == MTLPixelFormatBGRA8Unorm_sRGB);
        IOSurfaceRef surf = captured.iosurface;
        NSString *csDesc = describe_iosurface_colorspace(surf);
        uint32_t surfPixFmt = surf ? IOSurfaceGetPixelFormat(surf) : 0;
        char fourcc[5] = {
            (char)((surfPixFmt >> 24) & 0xFF),
            (char)((surfPixFmt >> 16) & 0xFF),
            (char)((surfPixFmt >> 8) & 0xFF),
            (char)(surfPixFmt & 0xFF),
            '\0',
        };

        uint8_t *raw = (uint8_t *)malloc(w * h * 4);
        if (!raw || !read_full_texture(device, queue, captured, raw)) {
            free(raw);
            fprintf(stderr, "syphon_alpha_check: texture readback failed\n");
            return 1;
        }

        uint8_t aMin = 255, aMax = 0;
        double aSum = 0.0;
        size_t totalPx = w * h;
        size_t opaquePx = 0;
        for (size_t i = 0; i < totalPx; i++) {
            uint8_t a = raw[i * 4 + 3];
            if (a < aMin) aMin = a;
            if (a > aMax) aMax = a;
            aSum += a;
            if (a == 255) opaquePx++;
        }

        NSArray *center = patch_raw_rgba(raw, w, h, bgra, 900, 480, 1020, 600);
        NSArray *tl = patch_raw_rgba(raw, w, h, bgra, 50, 50, 100, 100);
        NSArray *bg = patch_raw_rgba(raw, w, h, bgra, 200, 300, 320, 420);
        free(raw);

        NSDictionary *out = @{
            @"server": desc[SyphonServerDescriptionNameKey] ?: @"",
            @"app_name": desc[SyphonServerDescriptionAppNameKey] ?: @"",
            @"uuid": desc[SyphonServerDescriptionUUIDKey] ?: @"",
            @"width": @(w),
            @"height": @(h),
            @"mtl_pixel_format": pixel_format_name(captured.pixelFormat),
            @"iosurface_present": @(surf != NULL),
            @"iosurface_pixel_format_fourcc": surf ? [NSString stringWithUTF8String:fourcc] : @"",
            @"iosurface_color_space": csDesc,
            @"alpha_min": @(aMin),
            @"alpha_max": @(aMax),
            @"alpha_mean": @(round((aSum / (double)totalPx) * 1000.0) / 1000.0),
            @"opaque_pixel_fraction": @(round(((double)opaquePx / (double)totalPx) * 1000000.0) / 1000000.0),
            @"all_pixels_opaque": @(aMin == 255 && aMax == 255),
            @"center_patch_raw_rgba": center,
            @"top_left_raw_rgba": tl,
            @"background_raw_rgba": bg,
        };
        NSData *json = [NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingPrettyPrinted error:nil];
        fwrite(json.bytes, 1, json.length, stdout);
        fputc('\n', stdout);
        fflush(stdout);
    }
    return 0;
}
