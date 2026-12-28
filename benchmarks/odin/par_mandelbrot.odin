package main

import "core:fmt"
import "core:os"
import "core:strconv"
import "core:sync"
import "core:thread"
import "core:time"

Task_Data :: struct {
	pixels:         []u8,
	size:           int,
	rows_per_chunk: int,
	num_chunks:     int,
	max_iter:       u32,
	next_chunk:     ^int,
}

compute_rows :: proc(pixels: []u8, size: int, y_start: int, max_iter: u32) {
	inv_size := 1.0 / f64(size)
	rows := len(pixels) / size
	for dy in 0 ..< rows {
		y := y_start + dy
		ci := -1.5 + 3.0 * f64(y) * inv_size
		row_offset := dy * size
		for x in 0 ..< size {
			cr := -2.0 + 3.0 * f64(x) * inv_size
			zr: f64 = 0.0
			zi: f64 = 0.0
			iter: u32 = 0
			for iter < max_iter {
				zr2 := zr * zr
				zi2 := zi * zi
				if zr2 + zi2 > 4.0 {
					break
				}
				zi = 2.0 * zr * zi + ci
				zr = zr2 - zi2 + cr
				iter += 1
			}
			pixels[row_offset + x] = u8(iter & 0xff)
		}
	}
}

worker_proc :: proc(d: ^Task_Data) {
	chunk_bytes := d.rows_per_chunk * d.size
	for {
		idx := sync.atomic_add(d.next_chunk, 1)
		if idx >= d.num_chunks {
			break
		}
		byte_start := idx * chunk_bytes
		byte_end := byte_start + chunk_bytes
		if byte_end > len(d.pixels) {
			byte_end = len(d.pixels)
		}
		compute_rows(d.pixels[byte_start:byte_end], d.size, idx * d.rows_per_chunk, d.max_iter)
	}
}

main :: proc() {
	size := 4000
	threads_count := 12
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 1 {
			size = v
		}
	}
	if len(os.args) > 2 {
		if v, ok := strconv.parse_int(os.args[2]); ok && v >= 1 {
			threads_count = v
		}
	}
	max_iter: u32 = 256
	rows_per_chunk := 16

	start := time.tick_now()
	pixels := make([]u8, size * size)
	defer delete(pixels)

	if threads_count == 1 {
		compute_rows(pixels, size, 0, max_iter)
	} else {
		num_chunks := (size + rows_per_chunk - 1) / rows_per_chunk
		next_chunk := 0
		shared := Task_Data{
			pixels         = pixels,
			size           = size,
			rows_per_chunk = rows_per_chunk,
			num_chunks     = num_chunks,
			max_iter       = max_iter,
			next_chunk     = &next_chunk,
		}
		handles := make([dynamic]^thread.Thread, 0, threads_count)
		defer delete(handles)

		for _ in 0 ..< threads_count {
			th := thread.create_and_start_with_poly_data(&shared, worker_proc)
			append(&handles, th)
		}
		for th in handles {
			thread.join(th)
			thread.destroy(th)
		}
	}

	sum: u64 = 0
	for p in pixels {
		sum += u64(p)
	}
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=par_mandelbrot LANG=odin CHECKSUM=%d INTERNAL_NS=%d\n", sum, elapsed_ns)
}
