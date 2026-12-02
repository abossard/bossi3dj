// Native macOS helper to verify frontmostApplication, CGWindowListCopyWindowInfo counts,
// and programmatically occlude a target background window without taking focus or coming to front.
//
// Usage:
//   window_observer snapshot [PID]
//   window_observer cover TARGET_WID X Y W H DURATION_S
#import <AppKit/AppKit.h>
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#include <stdio.h>
#include <stdlib.h>

@interface NonActivatingCoverWindow : NSWindow
@end
@implementation NonActivatingCoverWindow
- (BOOL)canBecomeKeyWindow { return NO; }
- (BOOL)canBecomeMainWindow { return NO; }
@end

static void print_json(id obj) {
    NSError *err = nil;
    NSData *data = [NSJSONSerialization dataWithJSONObject:obj options:NSJSONWritingPrettyPrinted error:&err];
    if (!data) {
        fprintf(stderr, "window_observer: json error: %s\n", err.localizedDescription.UTF8String);
        exit(1);
    }
    fwrite(data.bytes, 1, data.length, stdout);
    fputc('\n', stdout);
    fflush(stdout);
}

static int cmd_snapshot(pid_t filterPid) {
    @autoreleasepool {
        NSRunningApplication *front = [[NSWorkspace sharedWorkspace] frontmostApplication];
        id frontPid = front ? @(front.processIdentifier) : [NSNull null];
        NSString *frontName = (front && front.localizedName) ? front.localizedName : @"";

        CFArrayRef list = CGWindowListCopyWindowInfo(kCGWindowListOptionAll, kCGNullWindowID);
        NSMutableArray *windows = [NSMutableArray array];
        NSMutableSet<NSNumber *> *threeHostPids = [NSMutableSet set];
        NSInteger layer0Count = 0;
        NSInteger onscreenCount = 0;

        if (list) {
            NSArray *arr = (__bridge NSArray *)list;
            for (NSDictionary *d in arr) {
                NSNumber *ownerPid = d[(id)kCGWindowOwnerPID];
                NSString *ownerName = d[(id)kCGWindowOwnerName] ?: @"";
                NSNumber *layerNum = d[(id)kCGWindowLayer] ?: @0;
                BOOL isOnScreen = [d[(id)kCGWindowIsOnscreen] boolValue];
                BOOL isThreeHost = [ownerName isEqualToString:@"three-host"];
                if (isThreeHost && ownerPid) {
                    [threeHostPids addObject:ownerPid];
                }
                BOOL match = (filterPid > 0) ? (ownerPid.intValue == (int)filterPid) : isThreeHost;
                if (!match) continue;

                NSDictionary *boundsDict = d[(id)kCGWindowBounds];
                CGRect r = CGRectZero;
                if (boundsDict) {
                    CGRectMakeWithDictionaryRepresentation((__bridge CFDictionaryRef)boundsDict, &r);
                }
                if (layerNum.integerValue == 0) {
                    layer0Count += 1;
                }
                if (isOnScreen) {
                    onscreenCount += 1;
                }
                [windows addObject:@{
                    @"window_id": d[(id)kCGWindowNumber] ?: @0,
                    @"owner_pid": ownerPid ?: @0,
                    @"owner_name": ownerName,
                    @"layer": layerNum,
                    @"is_onscreen": @(isOnScreen),
                    @"alpha": d[(id)kCGWindowAlpha] ?: @0,
                    @"bounds": @{
                        @"x": @(r.origin.x),
                        @"y": @(r.origin.y),
                        @"w": @(r.size.width),
                        @"h": @(r.size.height),
                    },
                }];
            }
            CFRelease(list);
        }

        NSArray *sortedPids = [[threeHostPids allObjects] sortedArrayUsingSelector:@selector(compare:)];
        print_json(@{
            @"frontmost_pid": frontPid,
            @"frontmost_name": frontName,
            @"three_host_pids": sortedPids,
            @"onscreen_window_count": @(onscreenCount),
            @"layer0_window_count": @(layer0Count),
            @"total_window_count": @(windows.count),
            @"windows": windows,
        });
    }
    return 0;
}

static int cmd_cover(NSInteger targetWid, double x, double y, double w, double h, double durationS) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];

        // Pad generously around the target frame so the target window is 100% covered.
        NSRect rect = NSMakeRect(x - 24.0, y - 24.0, w + 48.0, h + 48.0);
        NonActivatingCoverWindow *win = [[NonActivatingCoverWindow alloc]
            initWithContentRect:rect
                      styleMask:NSWindowStyleMaskBorderless
                        backing:NSBackingStoreBuffered
                          defer:NO];
        [win setOpaque:YES];
        [win setHasShadow:NO];
        [win setBackgroundColor:[NSColor colorWithCalibratedRed:0.15 green:0.15 blue:0.18 alpha:1.0]];
        [win setIgnoresMouseEvents:YES];
        [win setHidesOnDeactivate:NO];
        [win setLevel:NSNormalWindowLevel];
        [win setCollectionBehavior:(NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorIgnoresCycle)];

        // Order strictly above only the target window (behind every user app window, never taking focus).
        [win orderBack:nil];
        if (targetWid > 0) {
            [win orderWindow:NSWindowAbove relativeTo:targetWid];
        }
        [win display];

        NSInteger coverWid = [win windowNumber];
        printf("{\"cover_wid\": %ld, \"target_wid\": %ld}\n", (long)coverWid, (long)targetWid);
        fflush(stdout);

        NSDate *end = [NSDate dateWithTimeIntervalSinceNow:durationS];
        while ([end timeIntervalSinceNow] > 0) {
            [[NSRunLoop currentRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
        }
        [win orderOut:nil];
    }
    return 0;
}

int main(int argc, const char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: window_observer snapshot [PID] | cover TARGET_WID X Y W H DURATION_S\n");
        return 2;
    }
    NSString *cmd = [NSString stringWithUTF8String:argv[1]];
    if ([cmd isEqualToString:@"snapshot"]) {
        pid_t pid = (argc >= 3) ? (pid_t)atoi(argv[2]) : 0;
        return cmd_snapshot(pid);
    }
    if ([cmd isEqualToString:@"cover"]) {
        if (argc < 8) {
            fprintf(stderr, "Usage: window_observer cover TARGET_WID X Y W H DURATION_S\n");
            return 2;
        }
        return cmd_cover(atol(argv[2]), atof(argv[3]), atof(argv[4]), atof(argv[5]), atof(argv[6]), atof(argv[7]));
    }
    fprintf(stderr, "Unknown command: %s\n", argv[1]);
    return 2;
}
