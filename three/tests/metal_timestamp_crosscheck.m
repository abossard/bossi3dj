// Hardware Metal GPU timestamp cross-check for Apple Silicon TBDR behavior.
// Compares MTLCommandBuffer (GPUEndTime - GPUStartTime) against MTLCounterSampleBuffer
// stage-boundary timestamps on single-pass vs two-pass (heavy + light) 1080p 4x MSAA workloads.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static NSString * const kShader =
    @"#include <metal_stdlib>\n"
    @"using namespace metal;\n"
    @"struct V { float4 p [[position]]; float2 uv; };\n"
    @"vertex V vs(uint vid [[vertex_id]]) {\n"
    @"    float2 pos[3] = { float2(-1.0, -1.0), float2(3.0, -1.0), float2(-1.0, 3.0) };\n"
    @"    V o; o.p = float4(pos[vid], 0.0, 1.0); o.uv = pos[vid] * 0.5 + 0.5; return o;\n"
    @"}\n"
    @"fragment float4 fs_heavy(V in [[stage_in]], constant int &iters [[buffer(0)]], texture2d<float> noise [[texture(0)]]) {\n"
    @"    constexpr sampler s(mag_filter::linear, min_filter::linear, address::repeat);\n"
    @"    float3 acc = fract(float3(in.uv.x * 7.13, in.uv.y * 5.71, (in.uv.x + in.uv.y) * 3.31));\n"
    @"    float2 baseUv = in.uv * float2(3.75, 2.11);\n"
    @"    for (int i = 0; i < iters; i++) {\n"
    @"        float fi = float(i);\n"
    @"        float2 tapUv = fract(baseUv + acc.xy * 0.37 + float2(0.019, fi * 0.0618034));\n"
    @"        float3 samp = noise.sample(s, tapUv).rgb;\n"
    @"        float3 wave = sin(acc.yzx * 6.2831853 + samp.zxy * 3.1415926 + fi * 0.17) * 0.5 + 0.5;\n"
    @"        acc = fract(acc * 1.6180339 + samp * 0.73 + wave * 0.59);\n"
    @"    }\n"
    @"    return float4(acc * 0.16, 1.0);\n"
    @"}\n"
    @"fragment float4 fs_light(V in [[stage_in]], texture2d<float> src [[texture(0)]]) {\n"
    @"    constexpr sampler s(mag_filter::linear, min_filter::linear, address::clamp_to_edge);\n"
    @"    return float4(src.sample(s, in.uv).rgb, 1.0);\n"
    @"}\n";

static int cmp_double(const void *a, const void *b) {
    double da = *(const double *)a, db = *(const double *)b;
    return (da > db) - (da < db);
}

static double median_of(double *vals, int n) {
    qsort(vals, (size_t)n, sizeof(double), cmp_double);
    return vals[n / 2];
}

int main(void) {
    @autoreleasepool {
        id<MTLDevice> dev = MTLCreateSystemDefaultDevice();
        id<MTLCommandQueue> q = [dev newCommandQueue];
        NSError *err = nil;
        id<MTLLibrary> lib = [dev newLibraryWithSource:kShader options:nil error:&err];
        if (!lib) { fprintf(stderr, "shader err: %s\n", err.localizedDescription.UTF8String); return 1; }

        MTLRenderPipelineDescriptor *hp = [[MTLRenderPipelineDescriptor alloc] init];
        hp.vertexFunction = [lib newFunctionWithName:@"vs"];
        hp.fragmentFunction = [lib newFunctionWithName:@"fs_heavy"];
        hp.colorAttachments[0].pixelFormat = MTLPixelFormatRGBA16Float;
        hp.rasterSampleCount = 4;
        id<MTLRenderPipelineState> heavyPipe = [dev newRenderPipelineStateWithDescriptor:hp error:&err];

        MTLRenderPipelineDescriptor *lp = [[MTLRenderPipelineDescriptor alloc] init];
        lp.vertexFunction = [lib newFunctionWithName:@"vs"];
        lp.fragmentFunction = [lib newFunctionWithName:@"fs_light"];
        lp.colorAttachments[0].pixelFormat = MTLPixelFormatRGBA16Float;
        lp.rasterSampleCount = 1;
        id<MTLRenderPipelineState> lightPipe = [dev newRenderPipelineStateWithDescriptor:lp error:&err];

        const NSUInteger W = 1920, H = 1080;
        MTLTextureDescriptor *msaaD = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float width:W height:H mipmapped:NO];
        msaaD.textureType = MTLTextureType2DMultisample;
        msaaD.sampleCount = 4;
        msaaD.storageMode = MTLStorageModeMemoryless;
        msaaD.usage = MTLTextureUsageRenderTarget;
        id<MTLTexture> msaaTex = [dev newTextureWithDescriptor:msaaD];

        MTLTextureDescriptor *resD = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float width:W height:H mipmapped:NO];
        resD.storageMode = MTLStorageModePrivate;
        resD.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
        id<MTLTexture> resTex = [dev newTextureWithDescriptor:resD];
        id<MTLTexture> outTex = [dev newTextureWithDescriptor:resD];

        MTLTextureDescriptor *noiseD = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:512 height:512 mipmapped:NO];
        noiseD.storageMode = MTLStorageModeShared;
        noiseD.usage = MTLTextureUsageShaderRead;
        id<MTLTexture> noiseTex = [dev newTextureWithDescriptor:noiseD];
        uint8_t *nbuf = (uint8_t *)malloc(512 * 512 * 4);
        for (size_t i = 0; i < 512 * 512 * 4; i++) nbuf[i] = (uint8_t)((i * 73 + 19) & 0xFF);
        [noiseTex replaceRegion:MTLRegionMake2D(0, 0, 512, 512) mipmapLevel:0 withBytes:nbuf bytesPerRow:512 * 4];
        free(nbuf);

        id<MTLCounterSet> tsSet = nil;
        for (id<MTLCounterSet> cs in dev.counterSets) {
            if ([cs.name isEqualToString:MTLCommonCounterSetTimestamp]) { tsSet = cs; break; }
        }
        id<MTLCounterSampleBuffer> csb = nil;
        if (tsSet) {
            MTLCounterSampleBufferDescriptor *csd = [[MTLCounterSampleBufferDescriptor alloc] init];
            csd.counterSet = tsSet;
            csd.storageMode = MTLStorageModeShared;
            csd.sampleCount = 4;
            csb = [dev newCounterSampleBufferWithDescriptor:csd error:nil];
        }

        int iterList[] = {0, 1, 2, 4, 8, 12};
        int nIters = (int)(sizeof(iterList) / sizeof(iterList[0]));
        NSMutableArray *rows = [NSMutableArray array];

        for (int ii = 0; ii < nIters; ii++) {
            int iters = iterList[ii];
            double cmdMs[15], p1Ms[15], p2Ms[15], cmdHeavyOnly[15], cmdLightOnly[15];
            for (int r = 0; r < 18; r++) {
                // 1. Two-pass (heavy 4x MSAA + light resolve-copy) in ONE command buffer
                id<MTLCommandBuffer> cb = [q commandBuffer];
                MTLRenderPassDescriptor *r1 = [MTLRenderPassDescriptor renderPassDescriptor];
                r1.colorAttachments[0].texture = msaaTex;
                r1.colorAttachments[0].resolveTexture = resTex;
                r1.colorAttachments[0].loadAction = MTLLoadActionClear;
                r1.colorAttachments[0].storeAction = MTLStoreActionMultisampleResolve;
                if (csb) {
                    r1.sampleBufferAttachments[0].sampleBuffer = csb;
                    r1.sampleBufferAttachments[0].startOfVertexSampleIndex = 0;
                    r1.sampleBufferAttachments[0].endOfFragmentSampleIndex = 1;
                }
                id<MTLRenderCommandEncoder> e1 = [cb renderCommandEncoderWithDescriptor:r1];
                [e1 setRenderPipelineState:heavyPipe];
                [e1 setFragmentBytes:&iters length:sizeof(iters) atIndex:0];
                [e1 setFragmentTexture:noiseTex atIndex:0];
                [e1 drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
                [e1 endEncoding];

                MTLRenderPassDescriptor *r2 = [MTLRenderPassDescriptor renderPassDescriptor];
                r2.colorAttachments[0].texture = outTex;
                r2.colorAttachments[0].loadAction = MTLLoadActionDontCare;
                r2.colorAttachments[0].storeAction = MTLStoreActionStore;
                if (csb) {
                    r2.sampleBufferAttachments[0].sampleBuffer = csb;
                    r2.sampleBufferAttachments[0].startOfVertexSampleIndex = 2;
                    r2.sampleBufferAttachments[0].endOfFragmentSampleIndex = 3;
                }
                id<MTLRenderCommandEncoder> e2 = [cb renderCommandEncoderWithDescriptor:r2];
                [e2 setRenderPipelineState:lightPipe];
                [e2 setFragmentTexture:resTex atIndex:0];
                [e2 drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
                [e2 endEncoding];

                [cb commit];
                [cb waitUntilCompleted];

                // 2. Heavy pass alone
                id<MTLCommandBuffer> cbH = [q commandBuffer];
                MTLRenderPassDescriptor *rh = [MTLRenderPassDescriptor renderPassDescriptor];
                rh.colorAttachments[0].texture = msaaTex;
                rh.colorAttachments[0].resolveTexture = resTex;
                rh.colorAttachments[0].loadAction = MTLLoadActionClear;
                rh.colorAttachments[0].storeAction = MTLStoreActionMultisampleResolve;
                id<MTLRenderCommandEncoder> eh = [cbH renderCommandEncoderWithDescriptor:rh];
                [eh setRenderPipelineState:heavyPipe];
                [eh setFragmentBytes:&iters length:sizeof(iters) atIndex:0];
                [eh setFragmentTexture:noiseTex atIndex:0];
                [eh drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
                [eh endEncoding];
                [cbH commit];
                [cbH waitUntilCompleted];

                // 3. Light pass alone
                id<MTLCommandBuffer> cbL = [q commandBuffer];
                MTLRenderPassDescriptor *rl = [MTLRenderPassDescriptor renderPassDescriptor];
                rl.colorAttachments[0].texture = outTex;
                rl.colorAttachments[0].loadAction = MTLLoadActionDontCare;
                rl.colorAttachments[0].storeAction = MTLStoreActionStore;
                id<MTLRenderCommandEncoder> el = [cbL renderCommandEncoderWithDescriptor:rl];
                [el setRenderPipelineState:lightPipe];
                [el setFragmentTexture:resTex atIndex:0];
                [el drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
                [el endEncoding];
                [cbL commit];
                [cbL waitUntilCompleted];

                if (r >= 3) {
                    int idx = r - 3;
                    cmdMs[idx] = (cb.GPUEndTime - cb.GPUStartTime) * 1000.0;
                    cmdHeavyOnly[idx] = (cbH.GPUEndTime - cbH.GPUStartTime) * 1000.0;
                    cmdLightOnly[idx] = (cbL.GPUEndTime - cbL.GPUStartTime) * 1000.0;
                    p1Ms[idx] = 0.0; p2Ms[idx] = 0.0;
                    if (csb) {
                        NSData *d = [csb resolveCounterRange:NSMakeRange(0, 4)];
                        if (d && d.length >= 4 * sizeof(uint64_t)) {
                            const uint64_t *ts = (const uint64_t *)d.bytes;
                            p1Ms[idx] = (ts[1] >= ts[0]) ? ((double)(ts[1] - ts[0]) / 1e6) : 0.0;
                            p2Ms[idx] = (ts[3] >= ts[2]) ? ((double)(ts[3] - ts[2]) / 1e6) : 0.0;
                        }
                    }
                }
            }
            [rows addObject:@{
                @"iters": @(iters),
                @"cmd_two_pass_gpu_ms": @(round(median_of(cmdMs, 15) * 1000.0) / 1000.0),
                @"cmd_heavy_only_gpu_ms": @(round(median_of(cmdHeavyOnly, 15) * 1000.0) / 1000.0),
                @"cmd_light_only_gpu_ms": @(round(median_of(cmdLightOnly, 15) * 1000.0) / 1000.0),
                @"counter_pass1_heavy_ms": @(round(median_of(p1Ms, 15) * 1000.0) / 1000.0),
                @"counter_pass2_light_ms": @(round(median_of(p2Ms, 15) * 1000.0) / 1000.0),
            }];
        }

        NSDictionary *out = @{
            @"device": dev.name ?: @"",
            @"counter_set_available": @(csb != nil),
            @"rows": rows,
        };
        NSData *j = [NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingPrettyPrinted error:nil];
        fwrite(j.bytes, 1, j.length, stdout);
        fputc('\n', stdout);
    }
    return 0;
}
