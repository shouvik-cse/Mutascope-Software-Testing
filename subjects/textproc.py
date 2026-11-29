"""Small text-processing utilities."""


def is_palindrome(s):
    cleaned = [c.lower() for c in s if c.isalnum()]
    return cleaned == cleaned[::-1]


def caesar(s, k):
    out = []
    for c in s:
        if "a" <= c <= "z":
            out.append(chr((ord(c) - 97 + k) % 26 + 97))
        elif "A" <= c <= "Z":
            out.append(chr((ord(c) - 65 + k) % 26 + 65))
        else:
            out.append(c)
    return "".join(out)


def rle_encode(s):
    if not s:
        return ""
    out = []
    run = 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            run += 1
        else:
            out.append(str(run) + s[i - 1])
            run = 1
    out.append(str(run) + s[-1])
    return "".join(out)


def rle_decode(t):
    out = []
    num = 0
    for ch in t:
        if ch.isdigit():
            num = num * 10 + int(ch)
        else:
            if num == 0:
                raise ValueError("count")
            out.append(ch * num)
            num = 0
    if num != 0:
        raise ValueError("dangling")
    return "".join(out)


def top_words(s, k):
    counts = {}
    for w in s.lower().split():
        w = w.strip(".,!?")
        if w:
            counts[w] = counts.get(w, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in ranked[:k]]
