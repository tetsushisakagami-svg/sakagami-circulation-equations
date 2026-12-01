#define _POSIX_C_SOURCE 200809L

/* Juno-Val Audit Core v1.200: Linux command-line indicator audit. */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define MAX_INPUT 4096
#define RID_BYTES 16
#define RID_SIZE 33
#define JSON_SIZE (MAX_INPUT * 6 + 1)

typedef enum {
    STATUS_GREEN,
    STATUS_YELLOW,
    STATUS_RED
} AuditStatus;

typedef struct {
    AuditStatus status;
    int warnings;
    const char *message;
} AuditResult;

static const char *status_name(AuditStatus status)
{
    switch (status) {
    case STATUS_GREEN: return "GREEN";
    case STATUS_YELLOW: return "YELLOW";
    case STATUS_RED: return "RED";
    }
    return "UNKNOWN";
}

static int generate_request_id(char out[RID_SIZE])
{
    static const char hex[] = "0123456789abcdef";
    unsigned char bytes[RID_BYTES];
    size_t offset = 0;
    int fd = open("/dev/urandom", O_RDONLY | O_CLOEXEC);

    if (fd < 0)
        return -1;
    while (offset < sizeof(bytes)) {
        ssize_t n = read(fd, bytes + offset, sizeof(bytes) - offset);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0) {
            close(fd);
            return -1;
        }
        offset += (size_t)n;
    }
    if (close(fd) != 0)
        return -1;
    for (size_t i = 0; i < sizeof(bytes); ++i) {
        out[2 * i] = hex[bytes[i] >> 4];
        out[2 * i + 1] = hex[bytes[i] & 15];
    }
    out[RID_SIZE - 1] = '\0';
    return 0;
}

static int valid_utf8(const unsigned char *s, size_t length)
{
    size_t i = 0;
    while (i < length) {
        unsigned char c = s[i++];
        size_t remaining;
        uint32_t codepoint;
        uint32_t minimum;

        if (c < 0x80)
            continue;
        if (c >= 0xc2 && c <= 0xdf) {
            remaining = 1;
            codepoint = c & 0x1f;
            minimum = 0x80;
        } else if (c >= 0xe0 && c <= 0xef) {
            remaining = 2;
            codepoint = c & 0x0f;
            minimum = 0x800;
        } else if (c >= 0xf0 && c <= 0xf4) {
            remaining = 3;
            codepoint = c & 0x07;
            minimum = 0x10000;
        } else {
            return 0;
        }
        if (remaining > length - i)
            return 0;
        while (remaining > 0) {
            --remaining;
            c = s[i++];
            if ((c & 0xc0) != 0x80)
                return 0;
            codepoint = (codepoint << 6) | (c & 0x3f);
        }
        if (codepoint < minimum || codepoint > 0x10ffff ||
            (codepoint >= 0xd800 && codepoint <= 0xdfff))
            return 0;
    }
    return 1;
}

static AuditResult inspect_input(const char *input, size_t length)
{
    static const char *const patterns[] = {
        "<script", "eval(", "union select", "base64_decode"
    };
    AuditResult result = {STATUS_GREEN, 0, "No configured indicators detected"};
    char lower[MAX_INPUT + 1];

    if (length > MAX_INPUT)
        return (AuditResult){STATUS_RED, 0, "Input exceeds maximum size"};
    if (!valid_utf8((const unsigned char *)input, length))
        return (AuditResult){STATUS_RED, 0, "Input is not valid UTF-8"};

    for (size_t i = 0; i < length; ++i) {
        unsigned char c = (unsigned char)input[i];
        lower[i] = (c >= 'A' && c <= 'Z') ? (char)(c + ('a' - 'A')) : (char)c;
    }
    lower[length] = '\0';
    for (size_t i = 0; i < sizeof(patterns) / sizeof(patterns[0]); ++i)
        if (strstr(lower, patterns[i]) != NULL)
            ++result.warnings;
    if (result.warnings > 0) {
        result.status = STATUS_YELLOW;
        result.message = "Suspicious pattern indicators detected";
    }
    return result;
}

static int json_escape(const char *src, char *dst, size_t capacity)
{
    size_t j = 0;
    for (size_t i = 0; src[i] != '\0'; ++i) {
        unsigned char c = (unsigned char)src[i];
        char temp[7];
        const char *piece = temp;
        size_t n = 1;
        switch (c) {
        case '"': piece = "\\\""; n = 2; break;
        case '\\': piece = "\\\\"; n = 2; break;
        case '\n': piece = "\\n"; n = 2; break;
        case '\r': piece = "\\r"; n = 2; break;
        case '\t': piece = "\\t"; n = 2; break;
        default:
            if (c < 0x20) {
                (void)snprintf(temp, sizeof(temp), "\\u%04x", (unsigned int)c);
                n = 6;
            } else {
                temp[0] = (char)c;
            }
        }
        if (j + n >= capacity)
            return -1;
        memcpy(dst + j, piece, n);
        j += n;
    }
    dst[j] = '\0';
    return 0;
}

static int write_all(int fd, const char *data, size_t length)
{
    size_t offset = 0;
    while (offset < length) {
        ssize_t n = write(fd, data + offset, length - offset);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return -1;
        offset += (size_t)n;
    }
    return 0;
}

static int write_audit_log(const char *rid, const AuditResult *result)
{
    char timestamp[32], line[512];
    struct tm utc;
    struct stat st;
    time_t now = time(NULL);
    int rc = -1;
    int locked = 0;

    if (now == (time_t)-1 || gmtime_r(&now, &utc) == NULL ||
        strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &utc) == 0)
        return -1;
    int n = snprintf(line, sizeof(line),
                     "{\"timestamp\":\"%s\",\"request_id\":\"%s\","
                     "\"status\":\"%s\",\"warnings\":%d,\"message\":\"%s\"}\n",
                     timestamp, rid, status_name(result->status),
                     result->warnings, result->message);
    if (n < 0 || (size_t)n >= sizeof(line))
        return -1;

    int fd = open("audit.jsonl", O_WRONLY | O_CREAT | O_APPEND | O_NONBLOCK |
                  O_CLOEXEC | O_NOFOLLOW, 0600);
    if (fd < 0)
        return -1;
    while (flock(fd, LOCK_EX) != 0) {
        if (errno != EINTR)
            goto cleanup;
    }
    locked = 1;
    if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode) ||
        st.st_uid != geteuid() || (st.st_mode & 0077) != 0 || st.st_nlink != 1)
        goto cleanup;
    if (write_all(fd, line, (size_t)n) != 0 || fsync(fd) != 0)
        goto cleanup;
    rc = 0;

cleanup:
    if (locked && flock(fd, LOCK_UN) != 0)
        rc = -1;
    if (close(fd) != 0)
        rc = -1;
    return rc;
}

int main(int argc, char *argv[])
{
    char request_id[RID_SIZE], safe_input[JSON_SIZE];

    if (argc > 2) {
        fprintf(stderr, "Usage: %s [input]\n", argv[0]);
        return 3;
    }
    if (signal(SIGPIPE, SIG_IGN) == SIG_ERR) {
        fprintf(stderr, "Output signal setup failed\n");
        return 3;
    }
    const char *input = argc == 2 ? argv[1] : "index";
    size_t length = strnlen(input, MAX_INPUT + 1);
    if (generate_request_id(request_id) != 0) {
        fprintf(stderr, "Request ID generation failed\n");
        return 3;
    }
    AuditResult audit = inspect_input(input, length);
    if (write_audit_log(request_id, &audit) != 0) {
        fprintf(stderr, "Audit logging failed\n");
        return 3;
    }

    if (audit.status == STATUS_RED) {
        (void)snprintf(safe_input, sizeof(safe_input), "[input omitted]");
    } else if (json_escape(input, safe_input, sizeof(safe_input)) != 0) {
        fprintf(stderr, "Output encoding failed\n");
        return 3;
    }
    if (printf("{\"request_id\":\"%s\",\"status\":\"%s\","
               "\"warnings\":%d,\"input\":\"%s\"}\n",
               request_id, status_name(audit.status), audit.warnings,
               safe_input) < 0 || fflush(stdout) == EOF) {
        fprintf(stderr, "Output write failed\n");
        return 3;
    }
    return audit.status == STATUS_RED ? 2 : audit.status == STATUS_YELLOW ? 1 : 0;
}
