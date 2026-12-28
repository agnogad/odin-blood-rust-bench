package main

import "core:fmt"
import "core:os"
import "core:time"

parse_u64 :: #force_inline proc(data: []u8, pos: ^int) -> u64 {
	val: u64 = 0
	for pos^ < len(data) {
		b := data[pos^]
		if b >= '0' && b <= '9' {
			val = val * 10 + u64(b - '0')
			pos^ += 1
		} else {
			break
		}
	}
	return val
}

main :: proc() {
	path := "data/records.csv"
	if len(os.args) > 1 {
		path = os.args[1]
	}

	io_start := time.tick_now()
	data, err := os.read_entire_file(path, context.allocator)
	if err != nil {
		fmt.eprintf("error reading %s: %v\n", path, err)
		os.exit(1)
	}
	defer delete(data)
	io_ns := time.duration_nanoseconds(time.tick_since(io_start))

	parse_start := time.tick_now()
	pos := 0
	total_len := len(data)

	// Skip header line
	for pos < total_len && data[pos] != '\n' {
		pos += 1
	}
	if pos < total_len {
		pos += 1
	}

	rows: u64 = 0
	sum_revenue: u64 = 0
	max_score: u64 = 0
	cat_counts: [8]u64

	for pos < total_len {
		if data[pos] == '\n' || data[pos] == '\r' {
			pos += 1
			continue
		}
		_ = parse_u64(data, &pos)
		if pos < total_len && data[pos] == ',' {
			pos += 1
		}
		cat := parse_u64(data, &pos)
		if pos < total_len && data[pos] == ',' {
			pos += 1
		}
		price := parse_u64(data, &pos)
		if pos < total_len && data[pos] == ',' {
			pos += 1
		}
		qty := parse_u64(data, &pos)
		if pos < total_len && data[pos] == ',' {
			pos += 1
		}
		score := parse_u64(data, &pos)
		if pos < total_len && data[pos] == ',' {
			pos += 1
		}
		flag := parse_u64(data, &pos)
		for pos < total_len && data[pos] != '\n' {
			pos += 1
		}
		if pos < total_len {
			pos += 1
		}

		rows += 1
		if flag == 1 {
			sum_revenue += price * qty
		}
		if score > max_score {
			max_score = score
		}
		cat_counts[cat & 7] += 1
	}

	cat_hash: u64 = 0
	for i in 0 ..< 8 {
		cat_hash ~= cat_counts[i] * u64(i + 1)
	}
	parse_ns := time.duration_nanoseconds(time.tick_since(parse_start))
	total_ns := io_ns + parse_ns

	fmt.printf("BENCH=csv_scan LANG=odin CHECKSUM=%d:%d:%d:%d INTERNAL_NS=%d IO_NS=%d PARSE_NS=%d\n",
		rows, sum_revenue, max_score, cat_hash, total_ns, io_ns, parse_ns)
}
