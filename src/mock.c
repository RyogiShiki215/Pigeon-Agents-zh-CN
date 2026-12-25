#include <windows.h>
#include <string.h>

// Use the real process heap for tests without running the game.
#define API_ProcessHeap GetProcessHeap
#define API_Grow HeapReAlloc
#define API(t, offset) API_##t
#include "localize.c"

__declspec(dllexport) int run_sample(const B *in, U n, B *out, U *sizes, U count, U flags) {
    if (count > 16 || !n)
        return -1;
    Section secs[16] = {0};
    Job job = {0};
    job.strong = job.weak = 1;
    job.text = HeapAlloc(GetProcessHeap(), 0, n);
    if (!job.text)
        return -2;
    memcpy(job.text, in, n);
    job.cap = job.len = n;
    job.parts = secs;
    job.scap = job.count = count;
    job.keep = flags & 1;
    U pos = 0;
    for (U i = 0; i < count; ++i) {
        secs[i].start = pos;
        pos += sizes[i];
        secs[i].end = pos;
    }
    localize(0, &job);
    pos = 0;
    for (U i = 0; i < count; i++) {
        if (secs[i].start != pos)
            return -3;
        sizes[i] = secs[i].end - pos;
        pos = secs[i].end;
    }
    if (job.len > 2048 || job.cap < job.len || pos != job.len)
        return -4;
    memcpy(out, job.text, job.len);
    if (!HeapFree(GetProcessHeap(), 0, job.text))
        return -5;
    return (int)job.len;
}
