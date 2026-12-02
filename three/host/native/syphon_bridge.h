#ifndef BOSSI3DJ_SYPHON_BRIDGE_H
#define BOSSI3DJ_SYPHON_BRIDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct SyphonHost SyphonHost;

typedef struct {
    uint32_t window_id;
    uint32_t display_id;
    double scale;
    uint32_t logical_w;
    uint32_t logical_h;
    uint32_t backing_w;
    uint32_t backing_h;
    uint32_t display_px_w;
    uint32_t display_px_h;
    double display_hz;
    char display_name[128];
    bool exact_backing;
} VJWindowInfo;

typedef void (*SckFrameCallback)(
    void *user_data,
    uint64_t frame_id,
    double publish_ms,
    double timestamp_ms,
    uint32_t width,
    uint32_t height,
    uint64_t non_complete_count
);

typedef void (*GpuCompleteCallback)(
    void *user_data,
    uint64_t frame_id,
    double gpu_ms
);

typedef void (*SckErrorCallback)(
    void *user_data,
    bool fatal,
    const char *message
);

void vj_begin_latency_critical_activity(void);
double vj_monotonic_ms(void);
double vj_best_screen_scale_factor(uint32_t pixel_w, uint32_t pixel_h);
VJWindowInfo vj_window_prepare(void *ns_window_ptr, uint32_t pixel_w, uint32_t pixel_h);

SyphonHost *vj_syphon_create(
    const char *server_name,
    uint32_t width,
    uint32_t height,
    GpuCompleteCallback gpu_cb,
    void *user_data
);
double vj_syphon_publish_rgba(
    SyphonHost *host,
    const uint8_t *rgba_bytes,
    size_t byte_len,
    uint32_t width,
    uint32_t height,
    uint64_t *out_frame_id
);
int vj_syphon_start_sck(
    SyphonHost *host,
    uint32_t target_window_id,
    uint32_t width,
    uint32_t height,
    SckFrameCallback frame_cb,
    SckErrorCallback error_cb,
    void *user_data
);
void vj_syphon_destroy(SyphonHost *host);

#endif
