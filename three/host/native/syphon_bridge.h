#ifndef BOSSI3DJ_SYPHON_BRIDGE_H
#define BOSSI3DJ_SYPHON_BRIDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct SyphonHost SyphonHost;

typedef enum {
    VJ_WINDOW_STATE_OFFSCREEN = 0,
    VJ_WINDOW_STATE_BACKGROUND = 1,
    VJ_WINDOW_STATE_OCCLUDED = 2,
    VJ_WINDOW_STATE_MINIMIZED = 3,
    VJ_WINDOW_STATE_HIDDEN = 4,
    VJ_WINDOW_STATE_INVISIBLE = 5,
} VJWindowState;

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
    double frame_x;
    double frame_y;
    double frame_w;
    double frame_h;
    char display_name[128];
    bool exact_backing;
    bool display_asleep;
    bool screen_locked;
    bool window_visible;
    bool window_on_active_space;
    bool window_miniaturized;
    bool window_offscreen;
    bool window_is_visible_flag;
} VJWindowInfo;

typedef enum {
    VJ_PIXEL_FORMAT_RGBA8 = 0,
    VJ_PIXEL_FORMAT_BGRA8 = 1,
} VJPixelFormat;

typedef struct {
    uint64_t complete;
    uint64_t idle;
    uint64_t blank;
    uint64_t suspended;
    uint64_t started;
    uint64_t stopped;
    uint64_t unknown_status;
    uint64_t no_attachments;
    uint64_t nil_pixel_buffer;
    uint64_t nil_io_surface;
    uint64_t zero_surface_size;
    uint64_t nil_mtl_texture;
    bool display_asleep;
    bool screen_locked;
    bool window_visible;
    bool window_on_active_space;
    bool window_miniaturized;
    bool sck_started;
    bool sck_target_on_screen;
    bool sck_target_active;
} VJSckDiag;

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

void vj_app_set_accessory_policy(void);
void vj_begin_latency_critical_activity(void);
double vj_monotonic_ms(void);
double vj_best_screen_scale_factor(uint32_t pixel_w, uint32_t pixel_h);
VJWindowInfo vj_window_apply_state(
    void *ns_window_ptr,
    uint32_t pixel_w,
    uint32_t pixel_h,
    bool require_exact_backing,
    int32_t window_state,
    int32_t slot_index
);
VJWindowInfo vj_window_query_info(void *ns_window_ptr, uint32_t pixel_w, uint32_t pixel_h);

SyphonHost *vj_syphon_create(
    const char *server_name,
    uint32_t width,
    uint32_t height,
    GpuCompleteCallback gpu_cb,
    void *user_data
);
void vj_syphon_get_uuid(SyphonHost *host, char *buf, size_t buf_len);
void vj_syphon_set_window(
    SyphonHost *host,
    void *ns_window_ptr,
    uint32_t display_id
);
VJSckDiag vj_syphon_get_sck_diag(SyphonHost *host);
double vj_syphon_publish_rgba(
    SyphonHost *host,
    const uint8_t *rgba_bytes,
    size_t byte_len,
    uint32_t width,
    uint32_t height,
    uint64_t *out_frame_id
);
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
void vj_syphon_stop_sck(SyphonHost *host);
void vj_syphon_destroy(SyphonHost *host);

#endif
