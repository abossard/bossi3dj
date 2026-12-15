// A two-pass GLSL 1.20 framebuffer for offline Night Orchard shader reviews.
// Software is the default. An explicit accelerated job still uses just an FBO.
#define GL_SILENCE_DEPRECATION
#import <Foundation/Foundation.h>
#import <OpenGL/OpenGL.h>
#import <OpenGL/CGLRenderers.h>
#import <OpenGL/gl.h>
#import <OpenGL/glext.h>
#include <pthread/qos.h>

static void fail(NSString *message) {
    fprintf(stderr, "%s\n", message.UTF8String);
    exit(1);
}

static GLuint shader(GLenum kind, NSString *text) {
    GLuint id = glCreateShader(kind);
    const GLchar *source = text.UTF8String;
    glShaderSource(id, 1, &source, NULL);
    glCompileShader(id);
    GLint ok;
    glGetShaderiv(id, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        GLchar log[8192] = {0};
        glGetShaderInfoLog(id, sizeof(log), NULL, log);
        fail([NSString stringWithUTF8String:log]);
    }
    return id;
}

static GLuint program(NSString *fragment) {
    GLuint vs = shader(GL_VERTEX_SHADER, @"#version 120\nvoid main(){gl_Position=gl_Vertex;}");
    GLuint fs = shader(GL_FRAGMENT_SHADER, fragment);
    GLuint id = glCreateProgram();
    glAttachShader(id, vs);
    glAttachShader(id, fs);
    glLinkProgram(id);
    GLint ok;
    glGetProgramiv(id, GL_LINK_STATUS, &ok);
    if (!ok) {
        GLchar log[8192] = {0};
        glGetProgramInfoLog(id, sizeof(log), NULL, log);
        fail([NSString stringWithUTF8String:log]);
    }
    glDeleteShader(vs);
    glDeleteShader(fs);
    return id;
}

static void createTexture(GLuint texture, int w, int h) {
    glBindTexture(GL_TEXTURE_2D, texture);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, NULL);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
}

// Imported image samplers get their own texture units. Unit zero remains available
// for the previous stage. Bytes were decoded without a display colour transform.
static NSArray<NSNumber *> *bindImages(GLuint id, NSDictionary *images, int *nextUnit) {
    NSMutableArray<NSNumber *> *allocated = [NSMutableArray array];
    glUseProgram(id);
    for (NSString *name in images) {
        NSDictionary *image = images[name];
        int width = [image[@"width"] intValue], height = [image[@"height"] intValue];
        NSData *rgba = [NSData dataWithContentsOfFile:image[@"path"] options:NSDataReadingMappedIfSafe error:nil];
        if (width < 1 || height < 1 || rgba.length != (size_t)width * height * 4)
            fail(@"Invalid RGBA texture data");
        GLuint texture;
        glGenTextures(1, &texture);
        glActiveTexture(GL_TEXTURE0 + *nextUnit);
        createTexture(texture, width, height);
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE, rgba.bytes);
        glUniform1i(glGetUniformLocation(id, name.UTF8String), *nextUnit);
        ++(*nextUnit);
        [allocated addObject:@(texture)];
    }
    glActiveTexture(GL_TEXTURE0);
    return allocated;
}

static void draw(GLuint id, GLuint target, GLuint input, NSDictionary *uniforms, int w, int h) {
    glFramebufferTexture2DEXT(GL_FRAMEBUFFER_EXT, GL_COLOR_ATTACHMENT0_EXT, GL_TEXTURE_2D, target, 0);
    if (glCheckFramebufferStatusEXT(GL_FRAMEBUFFER_EXT) != GL_FRAMEBUFFER_COMPLETE_EXT)
        fail(@"Incomplete offscreen framebuffer");
    glViewport(0, 0, w, h);
    glUseProgram(id);
    glUniform2f(glGetUniformLocation(id, "RENDERSIZE"), w, h);
    for (NSString *key in uniforms)
        glUniform1f(glGetUniformLocation(id, key.UTF8String), [uniforms[key] floatValue]);
    glBindTexture(GL_TEXTURE_2D, input);
    if (input) glUniform1i(glGetUniformLocation(id, "inputImage"), 0);
    glBegin(GL_TRIANGLE_STRIP);
    glVertex2f(-1, -1); glVertex2f(1, -1);
    glVertex2f(-1,  1); glVertex2f(1,  1);
    glEnd();
}

int main(void) {
    @autoreleasepool {
        pthread_set_qos_class_self_np(QOS_CLASS_UTILITY, 0);
        NSData *data = [[NSFileHandle fileHandleWithStandardInput] readDataToEndOfFile];
        NSDictionary *job = [NSJSONSerialization JSONObjectWithData:data options:0 error:nil];
        if (!job) fail(@"Invalid render request");
        int w = [job[@"width"] intValue], h = [job[@"height"] intValue];
        if (w < 1 || h < 1) fail(@"Empty canvas");
        CGLPixelFormatAttribute software[] = {kCGLPFARendererID, kCGLRendererGenericFloatID, 0};
        CGLPixelFormatAttribute hardware[] = {kCGLPFAAccelerated, kCGLPFANoRecovery, 0};
        CGLPixelFormatAttribute *attrs = [job[@"accelerated"] boolValue] ? hardware : software;
        CGLPixelFormatObj format = NULL;
        CGLContextObj context = NULL;
        GLint formats = 0;
        if (CGLChoosePixelFormat(attrs, &format, &formats) != kCGLNoError || !format ||
            CGLCreateContext(format, NULL, &context) != kCGLNoError || !context ||
            CGLSetCurrentContext(context) != kCGLNoError)
            fail(@"Requested offscreen OpenGL context unavailable");
        fprintf(stderr, "%s / %s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION));
        GLuint scene = program(job[@"generator"]), finish = job[@"finish"] ? program(job[@"finish"]) : 0;
        GLuint fbo, textures[2];
        glGenFramebuffersEXT(1, &fbo);
        glBindFramebufferEXT(GL_FRAMEBUFFER_EXT, fbo);
        glGenTextures(2, textures);
        createTexture(textures[0], w, h);
        createTexture(textures[1], w, h);
        int unit = 1;
        NSArray *genImages = bindImages(scene, job[@"generatorImages"], &unit);
        NSArray *postImages = finish ? bindImages(finish, job[@"finishImages"], &unit) : @[];
        glDisable(GL_DITHER);
        size_t bytes = (size_t)w * h * 4;
        NSMutableData *pixels = [NSMutableData dataWithLength:bytes];
        NSUInteger index = 0;
        for (NSDictionary *frame in job[@"frames"]) {
            draw(scene, textures[0], 0, frame, w, h);
            if (finish) {
                NSDictionary *params = job[@"finishFrames"] ? job[@"finishFrames"][index] : job[@"finishValues"];
                draw(finish, textures[1], textures[0], params, w, h);
            }
            glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE, pixels.mutableBytes);
            GLenum error = glGetError();
            if (error != GL_NO_ERROR) fail([NSString stringWithFormat:@"OpenGL error 0x%x", error]);
            if (fwrite(pixels.bytes, 1, bytes, stdout) != bytes) return 1;
            ++index;
        }
        glDeleteProgram(scene);
        if (finish) glDeleteProgram(finish);
        for (NSNumber *number in [genImages arrayByAddingObjectsFromArray:postImages]) {
            GLuint texture = number.unsignedIntValue;
            glDeleteTextures(1, &texture);
        }
        glDeleteTextures(2, textures);
        glDeleteFramebuffersEXT(1, &fbo);
        CGLSetCurrentContext(NULL);
        CGLDestroyContext(context);
        CGLDestroyPixelFormat(format);
    }
    return 0;
}
