package main

import "core:fmt"
import "core:os"
import "core:strconv"
import "core:time"

main :: proc() {
	n := 1024
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 1 {
			n = v
		}
	}

	start := time.tick_now()
	total := n * n
	a := make([]f64, total)
	b := make([]f64, total)
	c := make([]f64, total)
	defer delete(a)
	defer delete(b)
	defer delete(c)

	for i in 0 ..< n {
		row := i * n
		for j in 0 ..< n {
			a[row + j] = f64((i * 131 + j * 17) % 1000) * 0.001
			b[row + j] = f64((i * 37 + j * 97) % 1000) * 0.001
		}
	}

	for i in 0 ..< n {
		row_i := i * n
		for k in 0 ..< n {
			r := a[row_i + k]
			row_k := k * n
			for j in 0 ..< n {
				c[row_i + j] += r * b[row_k + j]
			}
		}
	}

	trace: f64 = 0.0
	for i in 0 ..< n {
		trace += c[i * n + i]
	}
	checksum := trace + c[0] + c[total - 1]
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=matmul LANG=odin CHECKSUM=%.6f INTERNAL_NS=%d\n", checksum, elapsed_ns)
}
