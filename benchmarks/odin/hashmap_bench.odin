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
	n := 1_000_000
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 0 {
			n = v
		}
	}

	start := time.tick_now()
	m := make(map[u64]u64)
	defer delete(m)

	s1: u64 = 0xdead_beef_cafe_babe
	for i in 0 ..< n {
		k := splitmix64(&s1)
		m[k] = u64(i)
	}

	hits: u64 = 0
	found_sum: u64 = 0
	s2: u64 = 0xdead_beef_cafe_babe
	for _ in 0 ..< n {
		k := splitmix64(&s2)
		if v, ok := m[k]; ok {
			hits += 1
			found_sum += v
		}
	}
	for _ in 0 ..< n {
		k := splitmix64(&s1)
		if v, ok := m[k]; ok {
			hits += 1
			found_sum += v
		}
	}

	removed: u64 = 0
	s3: u64 = 0xdead_beef_cafe_babe
	for _ in 0 ..< (n / 2) {
		k := splitmix64(&s3)
		if k in m {
			delete_key(&m, k)
			removed += 1
		}
	}
	remaining := u64(len(m))
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=hashmap_fast LANG=odin CHECKSUM=%d:%d:%d:%d INTERNAL_NS=%d\n", hits, removed, remaining, found_sum, elapsed_ns)
}
