/* Play prepared stereo float32 PCM to BlackHole and report the DAC time of sample zero.
   PortAudio's callback time and the Syphon recorder's monotonic time are bridged once,
   before starting the stream. The default device never changes. */
#include <mach/mach_time.h>
#include <portaudio.h>
#include <stdio.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>

enum { RATE = 48000, CHANNELS = 2 };

typedef struct {
    float *pcm;
    size_t frames, cursor;
    double start;
    atomic_int started;
} Playback;

static int render(const void *in, void *out, unsigned long count,
                  const PaStreamCallbackTimeInfo *clock, PaStreamCallbackFlags flags, void *userdata) {
    (void)in;
    (void)flags;
    Playback *p = userdata;
    if (p->cursor == 0) {
        p->start = clock->outputBufferDacTime;
        atomic_store_explicit(&p->started, 1, memory_order_release);
    }
    size_t left = p->frames - p->cursor;
    size_t n = left < count ? left : count;
    float *target = out;
    memcpy(target, p->pcm + CHANNELS * p->cursor, CHANNELS * n * sizeof(float));
    memset(target + CHANNELS * n, 0, CHANNELS * (count - n) * sizeof(float));
    p->cursor += n;
    return p->cursor == p->frames ? paComplete : paContinue;
}

static void check(PaError code) {
    if (code < paNoError) {
        fprintf(stderr, "%s\n", Pa_GetErrorText(code));
        exit(1);
    }
}

static double host_time(void) {
    mach_timebase_info_data_t units;
    mach_timebase_info(&units);
    return (double)mach_absolute_time() * units.numer / units.denom * 1e-9;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    if (fseek(f, 0, SEEK_END) != 0) return 2;
    long bytes = ftell(f);
    if (bytes <= 0 || (size_t)bytes % (CHANNELS * sizeof(float))) return 2;
    rewind(f);
    Playback p = { .pcm = malloc((size_t)bytes), .frames = (size_t)bytes / (CHANNELS * sizeof(float)) };
    if (!p.pcm || fread(p.pcm, 1, (size_t)bytes, f) != (size_t)bytes) return 2;
    fclose(f);
    check(Pa_Initialize());
    PaStreamParameters output = { .device = paNoDevice, .channelCount = CHANNELS, .sampleFormat = paFloat32 };
    int devices = Pa_GetDeviceCount();
    check(devices);
    for (int index = 0; index < devices; ++index) {
        const PaDeviceInfo *device = Pa_GetDeviceInfo(index);
        if (device && !strcmp(device->name, "BlackHole 2ch") && device->maxOutputChannels >= CHANNELS) {
            output.device = index;
            output.suggestedLatency = device->defaultLowOutputLatency;
            break;
        }
    }
    if (output.device == paNoDevice) {
        fprintf(stderr, "BlackHole 2ch output unavailable\n");
        return 1;
    }
    PaStream *stream;
    check(Pa_OpenStream(&stream, NULL, &output, RATE, paFramesPerBufferUnspecified, paNoFlag, render, &p));
    double before = host_time();
    double device_time = Pa_GetStreamTime(stream);
    double offset = (before + host_time()) * 0.5 - device_time;
    atomic_init(&p.started, 0);
    check(Pa_StartStream(stream));
    while (!atomic_load_explicit(&p.started, memory_order_acquire)) {
        int running = Pa_IsStreamActive(stream);
        check(running);
        if (!running) return 1;
        Pa_Sleep(1);
    }
    printf("%.9f\n", p.start + offset);
    fflush(stdout);
    int active;
    while ((active = Pa_IsStreamActive(stream)) == 1) Pa_Sleep(20);
    check(active);
    check(Pa_CloseStream(stream));
    check(Pa_Terminate());
    free(p.pcm);
    return 0;
}
