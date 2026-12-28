package main

import "core:fmt"
import "core:os"
import "core:strconv"
import "core:time"

splitmix64 :: #force_inline proc(state: ^u64) -> u64 {
	state^ += 0x9e37_79b9_7f4a_7c15
	z := state^
	z = (z ~ (z >> 30)) * 0xbf58_476d_1ce4_e5b9
	z = (z ~ (z >> 27)) * 0x94d0_49bb_1331_11eb
	return z ~ (z >> 31)
}

main :: proc() {
	n := 8_000_000
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 0 {
			n = v
		}
	}

	start := time.tick_now()
	state: u64 = 0x1234_5678_9abc_def0
	src := make([]u64, n)
	dst := make([]u64, n)
	defer delete(src)
	defer delete(dst)

	for i in 0 ..< n {
		src[i] = splitmix64(&state)
	}

	for shift: uint = 0; shift < 64; shift += 8 {
		counts: [256]int
		for v in src {
			bucket := int((v >> shift) & 0xff)
			counts[bucket] += 1
		}
		offset := 0
		for b in 0 ..< 256 {
			tmp := counts[b]
			counts[b] = offset
			offset += tmp
		}
		for v in src {
			bucket := int((v >> shift) & 0xff)
			pos := counts[bucket]
			dst[pos] = v
			counts[bucket] = pos + 1
		}
		src, dst = dst, src
	}

	sorted_ok: u64 = 1
	for i in 1 ..< n {
		if src[i] < src[i - 1] {
			sorted_ok = 0
		}
	}
	hash: u64 = 14_695_981_039_346_656_037
	for i := 0; i < n; i += 1024 {
		hash = (hash ~ src[i]) * 1_099_511_628_211
	}
	if n > 0 {
		hash = (hash ~ src[n - 1]) * 1_099_511_628_211
	}
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=radix_sort LANG=odin CHECKSUM=%d:%d INTERNAL_NS=%d\n", sorted_ok, hash, elapsed_ns)
}
