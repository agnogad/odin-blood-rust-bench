package main

import "core:fmt"
import "core:os"
import "core:strconv"
import "core:time"

Tree :: struct {
	left, right: ^Tree,
}

bottom_up_tree :: proc(depth: int) -> ^Tree {
	node := new(Tree)
	if depth > 0 {
		node.left = bottom_up_tree(depth - 1)
		node.right = bottom_up_tree(depth - 1)
	}
	return node
}

item_check :: proc(tree: ^Tree) -> u64 {
	if tree == nil {
		return 0
	}
	return 1 + item_check(tree.left) + item_check(tree.right)
}

free_tree :: proc(tree: ^Tree) {
	if tree == nil {
		return
	}
	if tree.left != nil {
		free_tree(tree.left)
	}
	if tree.right != nil {
		free_tree(tree.right)
	}
	free(tree)
}

main :: proc() {
	max_depth := 18
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 0 {
			max_depth = v
		}
	}
	min_depth := 4
	if max_depth < min_depth + 2 {
		max_depth = min_depth + 2
	}

	start := time.tick_now()
	stretch_depth := max_depth + 1
	stretch_tree := bottom_up_tree(stretch_depth)
	stretch_check := item_check(stretch_tree)
	free_tree(stretch_tree)

	long_lived_tree := bottom_up_tree(max_depth)

	total_check := stretch_check
	for depth := min_depth; depth <= max_depth; depth += 2 {
		iterations := 1 << uint(max_depth - depth + min_depth)
		check: u64 = 0
		for _ in 0 ..< iterations {
			t := bottom_up_tree(depth)
			check += item_check(t)
			free_tree(t)
		}
		total_check += check
	}

	long_check := item_check(long_lived_tree)
	total_check += long_check
	free_tree(long_lived_tree)
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=binary_trees LANG=odin CHECKSUM=%d INTERNAL_NS=%d\n", total_check, elapsed_ns)
}
