#include <stdint.h>
#include <stddef.h>
typedef uint8_t B;
typedef uint32_t U;
typedef uint64_t Q;
typedef struct {
    B fmt[104];
    Q start, end;
    B tail[8];
} Section;
typedef struct {
    Q strong, weak, cap;
    B *text;
    Q len, scap;
    Section *parts;
    Q count;
    B wrap[24];
    float height;
    B linebreak, justify, round, keep, align;
} Job;
_Static_assert(sizeof(Section) == 128 && offsetof(Job, keep) == 0x5f, "epaint build 3354");
typedef struct {
    U hash, offset;
    uint16_t a, b;
    U caseless;
} Record;
typedef struct {
    U a, b;
    uint16_t len, translated;
    U labels;
} Pattern;
#include "words.h"

typedef void *(*ProcessHeap)(void);
typedef void *(*Grow)(void *, U, void *, Q);
// The standalone test harness supplies the Windows functions directly.
#ifndef API
#define API(t, offset) (*(t *)(base + (offset)))
#endif
static inline B fold(B c) { return (c >= 'A' && c <= 'Z') ? c + 32 : c; }
static inline int eq(const B *x, const B *y, U n) {
    for (U i = 0; i < n; i++)
        if (fold(x[i]) != fold(y[i]))
            return 0;
    return 1;
}
static void copy(B *out, const B *src, U n) {
    for (U i = 0; i < n; ++i)
        out[i] = src[i];
}
static inline const Record *lookup(const B *s, U n) {
    U h = 2166136261u;
    for (U i = 0; i < n; ++i)
        h = (h ^ fold(s[i])) * 16777619u;
    U l = 0, r = sizeof(rows) / sizeof(*rows);
    while (l < r) {
        U j = (l + r) >> 1;
        if (rows[j].hash < h)
            l = j + 1;
        else
            r = j;
    }
    for (; l < sizeof(rows) / sizeof(*rows) && rows[l].hash == h; ++l) {
        const Record *item = rows + l;
        if (item->a != n || !eq(s, words + item->offset, n))
            continue;
        if (item->caseless)
            return item;
        U k = 0;
        while (k < n && s[k] == words[item->offset + k])
            ++k;
        if (k == n)
            return item;
    }
    return NULL;
}
#define LIMIT 2048
static inline int space(B c) { return c == ' ' || c == '\n' || c == '\r' || c == '\t'; }
static inline int digit(B c) { return c >= '0' && c <= '9'; }
static int bot_number(const B *s, U n) {
    if (n < 5 || n > 7 || fold(s[0]) != 'b' || fold(s[1]) != 'o' || fold(s[2]) != 't' ||
        s[3] != ' ')
        return 0;
    for (U k = 4; k < n; k++)
        if (!digit(s[k]))
            return 0;
    return 1;
}
static inline int emit(B *dest, U limit, U *used, const B *src, U count) {
    if (*used > limit || count > limit - *used)
        return 0;
    copy(dest + *used, src, count);
    *used += count;
    return 1;
}
static int translate(const B *s, U n, B *dest, U limit) {
    U left = 0, end = n;
    while (left < n && space(s[left]))
        ++left;
    while (end > left && space(s[end - 1]))
        --end;
    if (end == left)
        return 0;
    const B *a = s + left;
    U m = end - left, tail = n - end;
    const Record *r = lookup(a, m);
    if (!r && m > 1 && (a[m - 1] == ':' || a[m - 1] == '!')) {
        r = lookup(a, m - 1);
        if (r) {
            --m;
            --end;
            ++tail;
        }
    }
    U cnt = 0;
    if (r) {
        if (left + r->b + tail > limit)
            return 0;
        copy(dest, s, left);
        copy(dest + left, words + r->offset + r->a, r->b);
        cnt = r->b;
    } else {
        for (U i = 0; i < sizeof(patterns) / sizeof(*patterns); ++i) {
            const Pattern *pat = &patterns[i];
            const B *fmt = words + pat->a, *z = words + pat->b;
            U len = pat->len, zn = pat->translated;
            if (len > m + 1 || (fmt[0] != '#' && fmt[0] != '~' && fold(fmt[0]) != fold(a[0])))
                continue;
            U x = 0, j = 0, found = 0, start[5], amount[5];
            while (x < len && j < m) {
                B token = fmt[x++];
                if (token == '#' || token == '~') {
                    if (found == 5)
                        break;
                    U begin = j;
                    if (token == '#') {
                        if (!digit(a[j]))
                            break;
                        while (j < m && digit(a[j]))
                            ++j;
                        if (j + 1 < m && a[j] == '.' && digit(a[j + 1])) {
                            ++j;
                            while (j < m && digit(a[j]))
                                ++j;
                        }
                    } else {
                        if (x == len)
                            j = m;
                        else {
                            U stop = x;
                            while (stop < len && fmt[stop] != '~' && fmt[stop] != '#')
                                ++stop;
                            if (stop == x)
                                break;
                            if (stop == len) {
                                if (len - x >= m - j || !eq(a + m - (len - x), fmt + x, len - x))
                                    break;
                                j = m - (len - x);
                            } else
                                while (j < m && (m - j < stop - x || !eq(a + j, fmt + x, stop - x)))
                                    ++j;
                        }
                        if (j == begin || j - begin > 256)
                            break;
                    }
                    start[found] = begin;
                    amount[found++] = j - begin;
                } else if (fold(a[j]) == fold(token))
                    ++j;
                else
                    break;
            }
            if (x != len || j != m || !found)
                continue;
            if (left + tail > limit)
                return 0;
            copy(dest, s, left);
            B *body = dest + left;
            U allowed = limit - left - tail;
            U index = 0;
            for (U t = 0; t < zn; ++t) {
                if (z[t] == '#' || z[t] == '~') {
                    if (index >= found)
                        return 0;
                    const B *arg = a + start[index];
                    U size = amount[index];
                    if (bot_number(arg, size)) {
                        if (!emit(body, allowed, &cnt, words + BOT_LABEL_OFFSET, BOT_LABEL_LENGTH))
                            return 0;
                        arg += 3;
                        size -= 3;
                    } else if (pat->labels & (1u << index)) {
                        const Record *sub = lookup(arg, size);
                        if (sub) {
                            arg = words + sub->offset + sub->a;
                            size = sub->b;
                        }
                    }
                    if (!emit(body, allowed, &cnt, arg, size))
                        return 0;
                    index++;
                } else {
                    if (cnt >= allowed)
                        return 0;
                    body[cnt++] = z[t];
                }
            }
            if (index != found)
                return 0;
            break;
        }
    }
    if (!cnt)
        return 0;
    copy(dest + left + cnt, s + end, tail);
    return (int)(left + cnt + tail);
}
static __attribute__((noinline)) void localize(uintptr_t base, Job *job) {
    if (job->strong != 1 || job->weak != 1 || job->len < 2 || job->len > 1024 ||
        job->cap < job->len || !job->count || job->count > 16 || job->count > job->scap ||
        job->keep || !job->parts || !job->text)
        return;
    Section *parts = job->parts;
    B out[LIMIT];
    U ends[16];
    U used = 0, prev = 0, changed = 0;
    for (U i = 0; i < job->count; i++) {
        if (parts[i].start != prev || parts[i].end < prev || parts[i].end > job->len)
            return;
        U n = (U)parts[i].end - prev;
        int result = translate(job->text + prev, n, out + used, LIMIT - used);
        if (!result) {
            if (n > LIMIT - used)
                return;
            copy(out + used, job->text + prev, n);
            result = n;
        } else
            changed = 1;
        used += result;
        ends[i] = used;
        prev += n;
    }
    if (!changed || prev != job->len || !used)
        return;
    if (used > job->cap) {
        void *heap = API(ProcessHeap, 0x59e73c0)();
        if (!heap)
            return;
        B *mem = API(Grow, 0x59e7478)(heap, 0, job->text, used);
        if (!mem)
            return;
        job->cap = used;
        job->text = mem;
    }
    copy(job->text, out, used);
    job->len = used;
    for (U i = 0; i < job->count; i++) {
        parts[i].start = i ? ends[i - 1] : 0;
        parts[i].end = ends[i];
    }
}
_Static_assert(sizeof(Job) == 104, "unexpected job size");
__attribute__((section(".begin"))) Job *zh_layout(Job *job, const Q *src, B parent) {
    uintptr_t base = (uintptr_t)&zh_layout - 0x5b0f000;
    copy((B *)job + 0x50, (const B *)src + 0x40, 24);
    if (parent)
        localize(base, job);
    return job;
}
