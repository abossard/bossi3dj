// Records the arrival time of every frame of one Syphon server for a set time, as JSON on stdout.
// three/tests/syphon_probe.m `monitor` gives only a summary; frame_budget.py needs each interval to count
// missed frames against 60 Hz and against 30 Hz.
//
//   syphon_arrivals --server NAME --duration S [--timeout S]
//   -> {"server", "width", "height", "duration_s", "frames", "arrivals_ms": [ms since the start, ...]}
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <QuartzCore/QuartzCore.h>
#import <Syphon/Syphon.h>
#include <stdio.h>
#include <string.h>

static double now_ms(void) { return CACurrentMediaTime() * 1000.0; }

static void pump(double s) { [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:s]]; }

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSString *name = nil;
        double duration = 10.0, timeout = 10.0;
        for (int i = 1; i + 1 < argc; i += 2) {
            if (!strcmp(argv[i], "--server")) name = [NSString stringWithUTF8String:argv[i + 1]];
            else if (!strcmp(argv[i], "--duration")) duration = atof(argv[i + 1]);
            else if (!strcmp(argv[i], "--timeout")) timeout = atof(argv[i + 1]);
        }
        if (!name) {
            fprintf(stderr, "usage: syphon_arrivals --server NAME --duration S [--timeout S]\n");
            return 2;
        }
        NSDictionary *desc = nil;
        double deadline = now_ms() + timeout * 1000.0;
        while (!desc && now_ms() < deadline) {
            pump(0.05);
            for (NSDictionary *d in [SyphonServerDirectory sharedDirectory].servers) {
                if ([d[SyphonServerDescriptionNameKey] isEqualToString:name]) desc = d;
            }
        }
        if (!desc) {
            fprintf(stderr, "syphon_arrivals: server %s not found\n", name.UTF8String);
            return 1;
        }

        NSLock *lock = [[NSLock alloc] init];
        NSMutableArray<NSNumber *> *arrivals = [NSMutableArray arrayWithCapacity:8192];
        __block BOOL started = NO;
        __block double startMs = 0.0;
        __block NSUInteger w = 0, h = 0;
        SyphonMetalClient *client = [[SyphonMetalClient alloc]
            initWithServerDescription:desc
                               device:MTLCreateSystemDefaultDevice()
                              options:nil
                      newFrameHandler:^(SyphonMetalClient *c) {
            double ts = now_ms();
            id<MTLTexture> tex = [c newFrameImage];
            if (!tex) return;
            [lock lock];
            if (started) {
                w = tex.width;
                h = tex.height;
                [arrivals addObject:@(round((ts - startMs) * 1000.0) / 1000.0)];
            }
            [lock unlock];
        }];
        if (!client || !client.isValid) {
            fprintf(stderr, "syphon_arrivals: client invalid\n");
            return 1;
        }
        pump(0.2);  // the first frame after connecting arrives off the frame grid
        [lock lock];
        started = YES;
        startMs = now_ms();
        [lock unlock];
        double endMs = startMs + duration * 1000.0;
        while (now_ms() < endMs) pump(0.05);
        [lock lock];
        started = NO;
        double elapsed = (now_ms() - startMs) / 1000.0;
        NSArray *copy = [arrivals copy];
        [lock unlock];
        pump(0.05);  // let a running frame handler finish before the client goes (syphon_probe SIGTRAP, kit-gpu-notes)
        [client stop];

        NSDictionary *out = @{
            @"server": name, @"width": @(w), @"height": @(h),
            @"duration_s": @(round(elapsed * 1000.0) / 1000.0),
            @"frames": @(copy.count), @"arrivals_ms": copy,
        };
        NSData *data = [NSJSONSerialization dataWithJSONObject:out options:0 error:nil];
        fwrite(data.bytes, 1, data.length, stdout);
        fputc('\n', stdout);
    }
    return 0;
}
