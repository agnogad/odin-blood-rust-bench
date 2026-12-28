use std::env;
use std::time::Instant;

struct Tree {
    left: Option<Box<Tree>>,
    right: Option<Box<Tree>>,
}

fn bottom_up_tree(depth: u32) -> Box<Tree> {
    if depth == 0 {
        Box::new(Tree {
            left: None,
            right: None,
        })
    } else {
        Box::new(Tree {
            left: Some(bottom_up_tree(depth - 1)),
            right: Some(bottom_up_tree(depth - 1)),
        })
    }
}

fn item_check(tree: &Tree) -> u64 {
    let l = tree.left.as_deref().map_or(0, item_check);
    let r = tree.right.as_deref().map_or(0, item_check);
    1 + l + r
}

fn main() {
    let max_depth: u32 = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(16);
    let min_depth: u32 = 4;
    let max_depth = max_depth.max(min_depth + 2);

    let start = Instant::now();
    let stretch_depth = max_depth + 1;
    let stretch_tree = bottom_up_tree(stretch_depth);
    let stretch_check = item_check(&stretch_tree);
    drop(stretch_tree);

    let long_lived_tree = bottom_up_tree(max_depth);

    let mut total_check = stretch_check;
    let mut depth = min_depth;
    while depth <= max_depth {
        let iterations = 1u64 << (max_depth - depth + min_depth);
        let mut check = 0u64;
        for _ in 0..iterations {
            let t = bottom_up_tree(depth);
            check += item_check(&t);
        }
        total_check += check;
        depth += 2;
    }

    let long_check = item_check(&long_lived_tree);
    total_check += long_check;
    let elapsed_ns = start.elapsed().as_nanos();

    println!("BENCH=binary_trees LANG=rust CHECKSUM={total_check} INTERNAL_NS={elapsed_ns}");
}
