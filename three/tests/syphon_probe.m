#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <ImageIO/ImageIO.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>
#import <Syphon/Syphon.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#include <arpa/inet.h>
#include <math.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static double now_ms(void) {
    return CACurrentMediaTime() * 1000.0;
}

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a;
    double db = *(const double *)b;
    return (da > db) - (da < db);
}

static double percentile_sorted(const double *arr, size_t n, double p) {
    if (n == 0) return 0.0;
    if (n == 1) return arr[0];
    double idx = p * (double)(n - 1);
    size_t lo = (size_t)floor(idx);
    size_t hi = (size_t)ceil(idx);
    double frac = idx - (double)lo;
    return arr[lo] * (1.0 - frac) + arr[hi] * frac;
}

static NSDictionary *summarize_doubles(NSArray<NSNumber *> *nums) {
    size_t n = nums.count;
    if (n == 0) {
        return @{@"count": @0, @"p50": [NSNull null], @"p95": [NSNull null], @"p99": [NSNull null], @"max": [NSNull null], @"mean": [NSNull null]};
    }
    double *buf = (double *)malloc(n * sizeof(double));
    double sum = 0.0;
    for (size_t i = 0; i < n; i++) {
        buf[i] = nums[i].doubleValue;
        sum += buf[i];
    }
    qsort(buf, n, sizeof(double), cmp_double);
    double p50 = percentile_sorted(buf, n, 0.50);
    double p95 = percentile_sorted(buf, n, 0.95);
    double p99 = percentile_sorted(buf, n, 0.99);
    double mx = buf[n - 1];
    double mean = sum / (double)n;
    free(buf);
    return @{
        @"count": @(n),
        @"p50": @(round(p50 * 1000.0) / 1000.0),
        @"p95": @(round(p95 * 1000.0) / 1000.0),
        @"p99": @(round(p99 * 1000.0) / 1000.0),
        @"max": @(round(mx * 1000.0) / 1000.0),
        @"mean": @(round(mean * 1000.0) / 1000.0),
    };
}

static void print_json(id obj) {
    NSError *err = nil;
    NSData *data = [NSJSONSerialization dataWithJSONObject:obj options:NSJSONWritingPrettyPrinted error:&err];
    if (!data) {
        fprintf(stderr, "json error: %s\n", err.localizedDescription.UTF8String);
        exit(1);
    }
    fwrite(data.bytes, 1, data.length, stdout);
    fputc('\n', stdout);
    fflush(stdout);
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
            if (nameOk && appOk) {
                return desc;
            }
        }
    }
    return nil;
}

static BOOL is_bgra_format(MTLPixelFormat fmt) {
    return fmt == MTLPixelFormatBGRA8Unorm || fmt == MTLPixelFormatBGRA8Unorm_sRGB;
}

// Read an arbitrary sub-rectangle from tex into dst (4 bytes/pixel, w*h*4 bytes), handling private storage via blit.
static BOOL read_texture_region(
    id<MTLDevice> device,
    id<MTLCommandQueue> queue,
    id<MTLTexture> tex,
    NSUInteger rx,
    NSUInteger ry,
    NSUInteger rw,
    NSUInteger rh,
    uint8_t *dst
) {
    if (!tex || rw == 0 || rh == 0) return NO;
    if (rx + rw > tex.width || ry + rh > tex.height) return NO;

    if (tex.storageMode == MTLStorageModeShared) {
        [tex getBytes:dst bytesPerRow:rw * 4 fromRegion:MTLRegionMake2D(rx, ry, rw, rh) mipmapLevel:0];
        return YES;
    }

    MTLTextureDescriptor *desc = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:tex.pixelFormat
                                                                                    width:rw
                                                                                   height:rh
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
             sourceOrigin:MTLOriginMake(rx, ry, 0)
               sourceSize:MTLSizeMake(rw, rh, 1)
                toTexture:staging
         destinationSlice:0
         destinationLevel:0
        destinationOrigin:MTLOriginMake(0, 0, 0)];
    [blit endEncoding];
    [cmd commit];
    [cmd waitUntilCompleted];
    [staging getBytes:dst bytesPerRow:rw * 4 fromRegion:MTLRegionMake2D(0, 0, rw, rh) mipmapLevel:0];
    return YES;
}

static double compute_patch_luma(const uint8_t *buf, size_t count_px, BOOL bgra) {
    double acc = 0.0;
    for (size_t i = 0; i < count_px; i++) {
        uint8_t c0 = buf[i * 4 + 0];
        uint8_t c1 = buf[i * 4 + 1];
        uint8_t c2 = buf[i * 4 + 2];
        double r = bgra ? c2 : c0;
        double g = c1;
        double b = bgra ? c0 : c2;
        acc += (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0;
    }
    return count_px > 0 ? acc / (double)count_px : 0.0;
}

static double center_luma_of_texture(id<MTLDevice> device, id<MTLCommandQueue> queue, id<MTLTexture> tex) {
    NSUInteger w = tex.width;
    NSUInteger h = tex.height;
    NSUInteger pw = w >= 64 ? 64 : w;
    NSUInteger ph = h >= 64 ? 64 : h;
    NSUInteger rx = (w - pw) / 2;
    NSUInteger ry = (h - ph) / 2;
    uint8_t *buf = (uint8_t *)malloc(pw * ph * 4);
    if (!buf) return -1.0;
    BOOL ok = read_texture_region(device, queue, tex, rx, ry, pw, ph, buf);
    double luma = ok ? compute_patch_luma(buf, pw * ph, is_bgra_format(tex.pixelFormat)) : -1.0;
    free(buf);
    return luma;
}

static BOOL write_png_rgba(NSString *path, const uint8_t *rgba, size_t w, size_t h) {
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef ctx = CGBitmapContextCreate(
        (void *)rgba,
        w,
        h,
        8,
        w * 4,
        cs,
        kCGImageAlphaPremultipliedLast | kCGBitmapByteOrder32Big
    );
    CGColorSpaceRelease(cs);
    if (!ctx) return NO;
    CGImageRef img = CGBitmapContextCreateImage(ctx);
    CGContextRelease(ctx);
    if (!img) return NO;
    NSURL *url = [NSURL fileURLWithPath:path];
    CGImageDestinationRef dest = CGImageDestinationCreateWithURL((__bridge CFURLRef)url, (__bridge CFStringRef)UTTypePNG.identifier, 1, NULL);
    if (!dest) {
        CGImageRelease(img);
        return NO;
    }
    CGImageDestinationAddImage(dest, img, NULL);
    BOOL ok = CGImageDestinationFinalize(dest);
    CFRelease(dest);
    CGImageRelease(img);
    return ok;
}

static int send_osc_float(int sock, struct sockaddr_in *addr, const char *osc_addr, float val) {
    uint8_t pkt[128];
    memset(pkt, 0, sizeof(pkt));
    size_t len = strlen(osc_addr);
    size_t addr_padded = ((len + 1) + 3) & ~3u;
    memcpy(pkt, osc_addr, len);
    pkt[addr_padded + 0] = ',';
    pkt[addr_padded + 1] = 'f';
    pkt[addr_padded + 2] = '\0';
    pkt[addr_padded + 3] = '\0';
    uint32_t bits = 0;
    memcpy(&bits, &val, sizeof(bits));
    uint32_t be = htonl(bits);
    memcpy(pkt + addr_padded + 4, &be, 4);
    size_t total = addr_padded + 8;
    ssize_t sent = sendto(sock, pkt, total, 0, (struct sockaddr *)addr, sizeof(*addr));
    return sent == (ssize_t)total ? 0 : -1;
}

// ---------- Commands ----------

static int cmd_list(double timeout_s) {
    SyphonServerDirectory *dir = [SyphonServerDirectory sharedDirectory];
    pump_runloop(timeout_s);
    NSMutableArray *out = [NSMutableArray array];
    for (NSDictionary *d in dir.servers) {
        [out addObject:@{
            @"name": d[SyphonServerDescriptionNameKey] ?: @"",
            @"app_name": d[SyphonServerDescriptionAppNameKey] ?: @"",
            @"uuid": d[SyphonServerDescriptionUUIDKey] ?: @"",
        }];
    }
    print_json(out);
    return 0;
}

static NSDictionary *analyze_and_save_texture(
    id<MTLDevice> device,
    id<MTLCommandQueue> queue,
    id<MTLTexture> captured,
    NSDictionary *desc,
    NSString *outPath
) {
    NSUInteger w = captured.width;
    NSUInteger h = captured.height;
    BOOL bgra = is_bgra_format(captured.pixelFormat);
    uint8_t *raw = (uint8_t *)malloc(w * h * 4);
    uint8_t *rgbaTopDown = (uint8_t *)malloc(w * h * 4);
    if (!read_texture_region(device, queue, captured, 0, 0, w, h, raw)) {
        free(raw);
        free(rgbaTopDown);
        return nil;
    }

    // Syphon IOSurfaces are stored bottom-up (OpenGL convention); reverse rows for top-down image.
    for (NSUInteger y = 0; y < h; y++) {
        const uint8_t *srcRow = raw + (h - 1 - y) * w * 4;
        uint8_t *dstRow = rgbaTopDown + y * w * 4;
        for (NSUInteger x = 0; x < w; x++) {
            uint8_t c0 = srcRow[x * 4 + 0];
            uint8_t c1 = srcRow[x * 4 + 1];
            uint8_t c2 = srcRow[x * 4 + 2];
            dstRow[x * 4 + 0] = bgra ? c2 : c0;
            dstRow[x * 4 + 1] = c1;
            dstRow[x * 4 + 2] = bgra ? c0 : c2;
            dstRow[x * 4 + 3] = srcRow[x * 4 + 3];
        }
    }
    free(raw);

    double fullAcc = 0.0, bgAcc = 0.0, centerAcc = 0.0;
    size_t bgCount = 0, centerCount = 0;
    double bgR = 0.0, bgG = 0.0, bgB = 0.0;

    NSUInteger cx0 = (w > 128) ? (w - 128) / 2 : 0;
    NSUInteger cy0 = (h > 128) ? (h - 128) / 2 : 0;
    for (NSUInteger y = 0; y < h; y++) {
        const uint8_t *row = rgbaTopDown + y * w * 4;
        for (NSUInteger x = 0; x < w; x++) {
            double r = row[x * 4 + 0] / 255.0;
            double g = row[x * 4 + 1] / 255.0;
            double b = row[x * 4 + 2] / 255.0;
            double luma = 0.2126 * r + 0.7152 * g + 0.0722 * b;
            fullAcc += luma;
            if (x < w / 2) {
                bgAcc += luma;
                bgR += r; bgG += g; bgB += b;
                bgCount++;
            }
            if (x >= cx0 && x < cx0 + 128 && y >= cy0 && y < cy0 + 128) {
                centerAcc += luma;
                centerCount++;
            }
        }
    }
    double fullLuma = fullAcc / (double)(w * h);
    double bgLuma = bgCount > 0 ? bgAcc / (double)bgCount : 0.0;
    double centerLuma = centerCount > 0 ? centerAcc / (double)centerCount : 0.0;
    bgR /= (double)bgCount; bgG /= (double)bgCount; bgB /= (double)bgCount;

    // 16x9 top-down mean luma grid matching tools/magic_show_proof.py.
    const NSUInteger cols = 16, rows = 9;
    NSMutableArray *lumaGrid = [NSMutableArray arrayWithCapacity:rows];
    for (NSUInteger j = 0; j < rows; j++) {
        NSMutableArray *gridRow = [NSMutableArray arrayWithCapacity:cols];
        NSUInteger y0 = (j * h) / rows;
        NSUInteger y1 = ((j + 1) * h) / rows;
        for (NSUInteger i = 0; i < cols; i++) {
            NSUInteger x0 = (i * w) / cols;
            NSUInteger x1 = ((i + 1) * w) / cols;
            double acc = 0.0;
            size_t cnt = 0;
            for (NSUInteger y = y0; y < y1; y += 4) {
                const uint8_t *row = rgbaTopDown + y * w * 4;
                for (NSUInteger x = x0; x < x1; x += 4) {
                    double r = row[x * 4 + 0] / 255.0;
                    double g = row[x * 4 + 1] / 255.0;
                    double b = row[x * 4 + 2] / 255.0;
                    acc += 0.2126 * r + 0.7152 * g + 0.0722 * b;
                    cnt++;
                }
            }
            double cell = cnt > 0 ? acc / (double)cnt : 0.0;
            [gridRow addObject:@(round(cell * 100000.0) / 100000.0)];
        }
        [lumaGrid addObject:gridRow];
    }

    size_t cubePixels = 0;
    double cubeXSum = 0.0, cubeYSum = 0.0, cubeDiffSum = 0.0;
    size_t upperRightCube = 0, lowerRightCube = 0;
    for (NSUInteger y = 0; y < h; y++) {
        const uint8_t *row = rgbaTopDown + y * w * 4;
        for (NSUInteger x = w / 2; x < w; x++) {
            double r = row[x * 4 + 0] / 255.0;
            double g = row[x * 4 + 1] / 255.0;
            double b = row[x * 4 + 2] / 255.0;
            double diff = (fabs(r - bgR) + fabs(g - bgG) + fabs(b - bgB)) / 3.0;
            if (diff > 0.12) {
                cubePixels++;
                cubeXSum += (double)x / (double)w;
                cubeYSum += (double)y / (double)h;
                cubeDiffSum += diff;
                if (y < h / 2) upperRightCube++;
                else lowerRightCube++;
            }
        }
    }

    if (outPath && outPath.length > 0) {
        if (!write_png_rgba(outPath, rgbaTopDown, w, h)) {
            free(rgbaTopDown);
            fprintf(stderr, "syphon_probe: failed writing PNG to %s\n", outPath.UTF8String);
            return nil;
        }
    }
    free(rgbaTopDown);

    double cubeFrac = (double)cubePixels / (double)(w * h);
    double cubeCx = cubePixels > 0 ? cubeXSum / (double)cubePixels : -1.0;
    double cubeCy = cubePixels > 0 ? cubeYSum / (double)cubePixels : -1.0;
    double cubeDiff = cubePixels > 0 ? cubeDiffSum / (double)cubePixels : 0.0;
    BOOL cubeVisible = cubePixels > 4000 && cubeDiff > 0.2;
    BOOL upright = cubeVisible && cubeCy < 0.5;

    return @{
        @"server": desc[SyphonServerDescriptionNameKey] ?: @"",
        @"app_name": desc[SyphonServerDescriptionAppNameKey] ?: @"",
        @"width": @(w),
        @"height": @(h),
        @"full_mean_luma": @(round(fullLuma * 10000.0) / 10000.0),
        @"background_mean_luma": @(round(bgLuma * 10000.0) / 10000.0),
        @"center_luma": @(round(centerLuma * 10000.0) / 10000.0),
        @"cube_pixels": @(cubePixels),
        @"cube_fraction": @(round(cubeFrac * 10000.0) / 10000.0),
        @"cube_centroid_x": @(round(cubeCx * 10000.0) / 10000.0),
        @"cube_centroid_y": @(round(cubeCy * 10000.0) / 10000.0),
        @"cube_mean_diff": @(round(cubeDiff * 10000.0) / 10000.0),
        @"upper_right_cube_pixels": @(upperRightCube),
        @"lower_right_cube_pixels": @(lowerRightCube),
        @"cube_visible": @(cubeVisible),
        @"upright": @(upright),
        @"luma_grid_16x9": lumaGrid,
        @"png": outPath ?: [NSNull null],
    };
}

static int cmd_grab(NSString *name, NSString *app, NSString *outPath, double timeout_s) {
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue = [device newCommandQueue];
    NSDictionary *desc = find_server(name, app, timeout_s);
    if (!desc) {
        fprintf(stderr, "syphon_probe: server not found (name=%s app=%s)\n",
                name ? name.UTF8String : "*", app ? app.UTF8String : "*");
        return 1;
    }

    __block BOOL gotFrame = NO;
    __block id<MTLTexture> captured = nil;
    SyphonMetalClient *client = [[SyphonMetalClient alloc]
        initWithServerDescription:desc
                           device:device
                          options:nil
                  newFrameHandler:^(SyphonMetalClient *c) {
        if (!gotFrame) {
            id<MTLTexture> t = [c newFrameImage];
            if (t) {
                captured = t;
                gotFrame = YES;
            }
        }
    }];
    if (!client || !client.isValid) {
        fprintf(stderr, "syphon_probe: SyphonMetalClient invalid\n");
        return 1;
    }
    double deadline = now_ms() + timeout_s * 1000.0;
    while (!gotFrame && now_ms() < deadline) {
        pump_runloop(0.02);
    }
    [client stop];
    if (!captured) {
        fprintf(stderr, "syphon_probe: timed out waiting for frame\n");
        return 1;
    }

    NSDictionary *info = analyze_and_save_texture(device, queue, captured, desc, outPath);
    if (!info) return 1;
    print_json(info);
    return 0;
}

static int cmd_grab_pair(
    NSString *nameA, NSString *appA, NSString *outA,
    NSString *nameB, NSString *appB, NSString *outB,
    double timeout_s
) {
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue = [device newCommandQueue];
    NSDictionary *descA = find_server(nameA, appA, timeout_s);
    if (!descA) {
        fprintf(stderr, "syphon_probe: server A not found (name=%s app=%s)\n",
                nameA ? nameA.UTF8String : "*", appA ? appA.UTF8String : "*");
        return 1;
    }
    NSDictionary *descB = find_server(nameB, appB, timeout_s);
    if (!descB) {
        fprintf(stderr, "syphon_probe: server B not found (name=%s app=%s)\n",
                nameB ? nameB.UTF8String : "*", appB ? appB.UTF8String : "*");
        return 1;
    }

    NSLock *lock = [[NSLock alloc] init];
    __block id<MTLTexture> texA = nil;
    __block id<MTLTexture> texB = nil;
    __block double tsA = 0.0, tsB = 0.0;
    __block BOOL armed = NO;

    SyphonMetalClient *clientA = [[SyphonMetalClient alloc]
        initWithServerDescription:descA device:device options:nil
                  newFrameHandler:^(SyphonMetalClient *c) {
        [lock lock];
        if (armed && !texA) {
            id<MTLTexture> t = [c newFrameImage];
            if (t) { texA = t; tsA = now_ms(); }
        }
        [lock unlock];
    }];
    SyphonMetalClient *clientB = [[SyphonMetalClient alloc]
        initWithServerDescription:descB device:device options:nil
                  newFrameHandler:^(SyphonMetalClient *c) {
        [lock lock];
        if (armed && !texB) {
            id<MTLTexture> t = [c newFrameImage];
            if (t) { texB = t; tsB = now_ms(); }
        }
        [lock unlock];
    }];
    if (!clientA || !clientA.isValid || !clientB || !clientB.isValid) {
        [clientA stop];
        [clientB stop];
        fprintf(stderr, "syphon_probe: SyphonMetalClient invalid in grab_pair\n");
        return 1;
    }

    // Arm both clients together so A and B frames are captured within one frame period of each other.
    [lock lock];
    armed = YES;
    [lock unlock];

    double deadline = now_ms() + timeout_s * 1000.0;
    while (now_ms() < deadline) {
        pump_runloop(0.01);
        [lock lock];
        BOOL both = (texA != nil && texB != nil);
        [lock unlock];
        if (both) break;
    }
    [clientA stop];
    [clientB stop];

    if (!texA || !texB) {
        fprintf(stderr, "syphon_probe: grab_pair timed out (gotA=%d gotB=%d)\n", texA != nil, texB != nil);
        return 1;
    }

    NSDictionary *infoA = analyze_and_save_texture(device, queue, texA, descA, outA);
    NSDictionary *infoB = analyze_and_save_texture(device, queue, texB, descB, outB);
    if (!infoA || !infoB) return 1;
    print_json(@{
        @"a": infoA,
        @"b": infoB,
        @"capture_skew_ms": @(round(fabs(tsB - tsA) * 1000.0) / 1000.0),
    });
    return 0;
}

@interface LatencyTarget : NSObject
@property (nonatomic, strong) NSString *label;
@property (nonatomic, strong) id<MTLDevice> device;
@property (nonatomic, strong) id<MTLCommandQueue> queue;
@property (nonatomic, strong) SyphonMetalClient *client;
@property (nonatomic, assign) int framesSeen;
@property (nonatomic, assign) double lastLuma;
@property (nonatomic, assign) int activeStep;
@property (nonatomic, assign) int targetHigh; // 1 for >= 0.5, 0 for <= 0.5
@property (nonatomic, assign) BOOL baselineOpposite;
@property (nonatomic, assign) double sendMs;
@property (nonatomic, assign) BOOL matched;
@property (nonatomic, assign) double matchedLatencyMs;
@property (nonatomic, strong) NSMutableArray<NSNumber *> *latencies;
@property (nonatomic, assign) int missed;
@end

@implementation LatencyTarget
- (instancetype)initWithLabel:(NSString *)lbl device:(id<MTLDevice>)dev {
    self = [super init];
    if (self) {
        _label = lbl;
        _device = dev;
        _queue = [dev newCommandQueue];
        _activeStep = -1;
        _lastLuma = -1.0;
        _latencies = [NSMutableArray array];
    }
    return self;
}
@end

static int cmd_latency(
    int oscPort,
    int steps,
    NSString *nameA, NSString *appA,
    NSString *nameB, NSString *appB,
    double timeout_s
) {
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    NSDictionary *descA = find_server(nameA, appA, timeout_s);
    if (!descA) {
        fprintf(stderr, "syphon_probe: server A not found (name=%s app=%s)\n",
                nameA ? nameA.UTF8String : "*", appA ? appA.UTF8String : "*");
        return 1;
    }

    NSMutableArray<LatencyTarget *> *targets = [NSMutableArray array];
    LatencyTarget *tA = [[LatencyTarget alloc] initWithLabel:@"host" device:device];
    [targets addObject:tA];

    LatencyTarget *tB = nil;
    NSDictionary *descB = nil;
    if ((nameB && nameB.length > 0) || (appB && appB.length > 0)) {
        descB = find_server(nameB, appB, timeout_s);
        if (!descB) {
            fprintf(stderr, "syphon_probe: server B not found (name=%s app=%s)\n",
                    nameB ? nameB.UTF8String : "*", appB ? appB.UTF8String : "*");
            return 1;
        }
        tB = [[LatencyTarget alloc] initWithLabel:@"magic" device:device];
        [targets addObject:tB];
    }

    NSLock *stateLock = [[NSLock alloc] init];
    void (^attachClient)(LatencyTarget *, NSDictionary *) = ^(LatencyTarget *t, NSDictionary *desc) {
        t.client = [[SyphonMetalClient alloc]
            initWithServerDescription:desc
                               device:device
                              options:nil
                      newFrameHandler:^(SyphonMetalClient *c) {
            double arrivalMs = now_ms();
            id<MTLTexture> tex = [c newFrameImage];
            if (!tex) return;
            double luma = center_luma_of_texture(t.device, t.queue, tex);
            if (luma < 0.0) return;

            [stateLock lock];
            t.framesSeen += 1;
            t.lastLuma = luma;
            if (t.activeStep >= 0 && !t.matched && t.baselineOpposite && arrivalMs >= t.sendMs) {
                BOOL crossed = t.targetHigh ? (luma >= 0.5) : (luma <= 0.5);
                if (crossed) {
                    t.matched = YES;
                    t.matchedLatencyMs = arrivalMs - t.sendMs;
                }
            }
            [stateLock unlock];
        }];
    };

    attachClient(tA, descA);
    if (tB && descB) attachClient(tB, descB);

    // Wait for frames on all targets.
    double waitStart = now_ms();
    while (now_ms() - waitStart < timeout_s * 1000.0) {
        pump_runloop(0.02);
        [stateLock lock];
        BOOL allLive = YES;
        for (LatencyTarget *t in targets) {
            if (t.framesSeen < 2) allLive = NO;
        }
        [stateLock unlock];
        if (allLive) break;
    }

    int sock = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons((uint16_t)oscPort);
    inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr);

    // Settle to black (level=0) before step 0.
    send_osc_float(sock, &addr, "/vj/level", 0.0f);
    pump_runloop(0.4);

    // Deterministic LCG for reproducible random gaps in [300, 700] ms.
    uint64_t rng = 0x5EED123456789ABCULL;
    for (int step = 0; step < steps; step++) {
        int targetHigh = (step % 2 == 0) ? 1 : 0;
        float val = targetHigh ? 1.0f : 0.0f;

        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        double gapMs = 300.0 + ((double)((rng >> 33) % 40001) / 100.0); // [300.0, 700.0]

        double tSend = now_ms();
        [stateLock lock];
        for (LatencyTarget *t in targets) {
            t.activeStep = step;
            t.targetHigh = targetHigh;
            t.baselineOpposite = targetHigh ? (t.lastLuma >= 0.0 && t.lastLuma < 0.5) : (t.lastLuma > 0.5);
            t.sendMs = tSend;
            t.matched = NO;
            t.matchedLatencyMs = -1.0;
        }
        [stateLock unlock];

        send_osc_float(sock, &addr, "/vj/level", val);

        double stepDeadline = tSend + fmax(gapMs, 250.0);
        double maxWait = tSend + 1000.0;
        while (now_ms() < maxWait) {
            pump_runloop(0.005);
            [stateLock lock];
            BOOL allMatched = YES;
            for (LatencyTarget *t in targets) {
                if (!t.matched) allMatched = NO;
            }
            [stateLock unlock];
            if (allMatched && now_ms() >= stepDeadline) break;
        }

        [stateLock lock];
        for (LatencyTarget *t in targets) {
            if (t.matched) {
                [t.latencies addObject:@(round(t.matchedLatencyMs * 1000.0) / 1000.0)];
            } else {
                t.missed += 1;
            }
            t.activeStep = -1;
        }
        [stateLock unlock];
    }

    close(sock);
    pump_runloop(0.05);
    for (LatencyTarget *t in targets) {
        [t.client stop];
    }

    NSMutableDictionary *result = [NSMutableDictionary dictionary];
    result[@"steps"] = @(steps);
    result[@"osc_port"] = @(oscPort);
    for (LatencyTarget *t in targets) {
        NSDictionary *s = summarize_doubles(t.latencies);
        result[t.label] = @{
            @"p50_ms": s[@"p50"],
            @"p95_ms": s[@"p95"],
            @"p99_ms": s[@"p99"],
            @"max_ms": s[@"max"],
            @"mean_ms": s[@"mean"],
            @"count": s[@"count"],
            @"missed": @(t.missed),
            @"frames_seen": @(t.framesSeen),
        };
    }
    print_json(result);
    return 0;
}

static double main_display_refresh_hz(void) {
    CGDisplayModeRef mode = CGDisplayCopyDisplayMode(CGMainDisplayID());
    double hz = 0.0;
    if (mode) {
        hz = CGDisplayModeGetRefreshRate(mode);
        CGDisplayModeRelease(mode);
    }
    return hz > 0.0 ? hz : 60.0;
}

static int cmd_monitor(NSString *name, NSString *app, double duration_s, double timeout_s, double refresh_hz) {
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    NSDictionary *desc = find_server(name, app, timeout_s);
    if (!desc) {
        fprintf(stderr, "syphon_probe: server not found (name=%s app=%s)\n",
                name ? name.UTF8String : "*", app ? app.UTF8String : "*");
        return 1;
    }

    NSLock *lock = [[NSLock alloc] init];
    NSMutableArray<NSNumber *> *intervals = [NSMutableArray arrayWithCapacity:4096];
    __block double lastTs = -1.0;
    __block uint64_t frames = 0;
    __block NSUInteger lastW = 0, lastH = 0;
    __block BOOL started = NO;

    double startMs = 0.0;
    double endMs = 0.0;

    SyphonMetalClient *client = [[SyphonMetalClient alloc]
        initWithServerDescription:desc
                           device:device
                          options:nil
                  newFrameHandler:^(SyphonMetalClient *c) {
        double ts = now_ms();
        id<MTLTexture> tex = [c newFrameImage];
        if (!tex) return;
        [lock lock];
        if (started) {
            lastW = tex.width;
            lastH = tex.height;
            if (lastTs >= 0.0) {
                [intervals addObject:@(ts - lastTs)];
            }
            lastTs = ts;
            frames += 1;
        }
        [lock unlock];
    }];
    if (!client || !client.isValid) {
        fprintf(stderr, "syphon_probe: SyphonMetalClient invalid\n");
        return 1;
    }

    // Brief 0.2s settle so initial connection frame doesn't skew intervals.
    pump_runloop(0.2);
    [lock lock];
    started = YES;
    startMs = now_ms();
    endMs = startMs + duration_s * 1000.0;
    [lock unlock];

    while (now_ms() < endMs) {
        pump_runloop(0.05);
    }

    [lock lock];
    started = NO;
    double elapsedS = (now_ms() - startMs) / 1000.0;
    NSArray<NSNumber *> *copy = [intervals copy];
    uint64_t totalFrames = frames;
    NSUInteger w = lastW, h = lastH;
    [lock unlock];

    [client stop];

    double displayHz = main_display_refresh_hz();
    double targetHz = refresh_hz > 0.0 ? refresh_hz : 60.0;
    double refreshIntervalS = 1.0 / targetHz;
    long long expectedFrames = (long long)llround(elapsedS / refreshIntervalS);
    long long missedVsyncs = expectedFrames - (long long)totalFrames;
    if (missedVsyncs < 0) missedVsyncs = 0;

    NSDictionary *summary = summarize_doubles(copy);
    print_json(@{
        @"server": desc[SyphonServerDescriptionNameKey] ?: @"",
        @"app_name": desc[SyphonServerDescriptionAppNameKey] ?: @"",
        @"width": @(w),
        @"height": @(h),
        @"duration_s": @(round(elapsedS * 1000.0) / 1000.0),
        @"display_hz": @(round(displayHz * 100.0) / 100.0),
        @"refresh_hz": @(round(targetHz * 100.0) / 100.0),
        @"refresh_interval_ms": @(round((refreshIntervalS * 1000.0) * 1000.0) / 1000.0),
        @"expected_frames": @(expectedFrames),
        @"frames_received": @(totalFrames),
        @"frames_dropped": @(missedVsyncs),
        @"fps": @(elapsedS > 0 ? round(((double)totalFrames / elapsedS) * 100.0) / 100.0 : 0.0),
        @"frame_interval_ms": summary,
    });
    return 0;
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc < 2) {
            fprintf(stderr, "Usage: syphon_probe <list|grab|grab_pair|latency|monitor> [options]\n");
            return 2;
        }
        NSString *cmd = [NSString stringWithUTF8String:argv[1]];
        NSString *server = nil, *app = nil, *outPath = nil;
        NSString *serverA = nil, *appA = nil, *outA = nil, *serverB = nil, *appB = nil, *outB = nil;
        double timeout_s = 10.0, duration_s = 10.0, refresh_hz = 60.0;
        int oscPort = 19201, steps = 50;

        for (int i = 2; i < argc; i++) {
            NSString *a = [NSString stringWithUTF8String:argv[i]];
            if ([a isEqualToString:@"--server"] && i + 1 < argc) server = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--app"] && i + 1 < argc) app = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--out"] && i + 1 < argc) outPath = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--server-a"] && i + 1 < argc) serverA = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--app-a"] && i + 1 < argc) appA = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--out-a"] && i + 1 < argc) outA = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--server-b"] && i + 1 < argc) serverB = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--app-b"] && i + 1 < argc) appB = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--out-b"] && i + 1 < argc) outB = [NSString stringWithUTF8String:argv[++i]];
            else if ([a isEqualToString:@"--timeout"] && i + 1 < argc) timeout_s = atof(argv[++i]);
            else if ([a isEqualToString:@"--duration"] && i + 1 < argc) duration_s = atof(argv[++i]);
            else if ([a isEqualToString:@"--refresh-hz"] && i + 1 < argc) refresh_hz = atof(argv[++i]);
            else if ([a isEqualToString:@"--osc-port"] && i + 1 < argc) oscPort = atoi(argv[++i]);
            else if ([a isEqualToString:@"--steps"] && i + 1 < argc) steps = atoi(argv[++i]);
        }

        if ([cmd isEqualToString:@"list"]) return cmd_list(timeout_s);
        if ([cmd isEqualToString:@"grab"]) return cmd_grab(server, app, outPath, timeout_s);
        if ([cmd isEqualToString:@"grab_pair"]) return cmd_grab_pair(serverA, appA, outA, serverB, appB, outB, timeout_s);
        if ([cmd isEqualToString:@"latency"]) return cmd_latency(oscPort, steps, serverA, appA, serverB, appB, timeout_s);
        if ([cmd isEqualToString:@"monitor"]) return cmd_monitor(server, app, duration_s, timeout_s, refresh_hz);

        fprintf(stderr, "unknown command: %s\n", cmd.UTF8String);
        return 2;
    }
}
