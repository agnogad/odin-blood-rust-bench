package main

import "core:fmt"
import "core:os"
import "core:strconv"
import "core:time"

main :: proc() {
	limit := 50_000_000
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 2 {
			limit = v
		}
	}

	start := time.tick_now()
	is_prime := make([]u8, limit + 1)
	defer delete(is_prime)
	for i in 0 ..= limit {
		is_prime[i] = 1
	}
	is_prime[0] = 0
	if limit >= 1 {
		is_prime[1] = 0
	}

	i := 2
	for i * i <= limit {
		if is_prime[i] == 1 {
			j := i * i
			for j <= limit {
				is_prime[j] = 0
				j += i
			}
		}
		i += 1
	}

	count: u64 = 0
	sum: u64 = 0
	for idx in 0 ..= limit {
		if is_prime[idx] == 1 {
			count += 1
			sum += u64(idx)
		}
	}
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=sieve LANG=odin CHECKSUM=%d:%d INTERNAL_NS=%d\n", count, sum, elapsed_ns)
}
