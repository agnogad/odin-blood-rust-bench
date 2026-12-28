use std::env;
use std::time::Instant;

const PI: f64 = core::f64::consts::PI;
const SOLAR_MASS: f64 = 4.0 * PI * PI;
const DAYS_PER_YEAR: f64 = 365.24;

#[derive(Clone, Copy, Debug)]
struct Body {
    x: f64,
    y: f64,
    z: f64,
    vx: f64,
    vy: f64,
    vz: f64,
    mass: f64,
}

fn initial_bodies() -> [Body; 5] {
    [
        Body {
            x: 0.0,
            y: 0.0,
            z: 0.0,
            vx: 0.0,
            vy: 0.0,
            vz: 0.0,
            mass: SOLAR_MASS,
        },
        Body {
            x: 4.841_431_442_464_721,
            y: -1.160_320_044_027_428_4,
            z: -0.103_622_044_471_123_11,
            vx: 1.660_076_642_744_037e-3 * DAYS_PER_YEAR,
            vy: 7.699_011_184_197_404e-3 * DAYS_PER_YEAR,
            vz: -6.904_600_169_720_63e-5 * DAYS_PER_YEAR,
            mass: 9.547_919_384_243_266e-4 * SOLAR_MASS,
        },
        Body {
            x: 8.343_366_718_244_58,
            y: 4.124_798_564_124_305,
            z: -4.035_234_171_143_214e-1,
            vx: -2.767_425_107_268_624e-3 * DAYS_PER_YEAR,
            vy: 4.998_528_012_349_172e-3 * DAYS_PER_YEAR,
            vz: 2.304_172_975_737_639_3e-5 * DAYS_PER_YEAR,
            mass: 2.858_859_806_661_308e-4 * SOLAR_MASS,
        },
        Body {
            x: 1.289_436_956_213_913_1e1,
            y: -1.511_115_140_169_863_1e1,
            z: -2.233_075_788_926_557_3e-1,
            vx: 2.964_601_375_647_616e-3 * DAYS_PER_YEAR,
            vy: 2.378_471_739_594_809_5e-3 * DAYS_PER_YEAR,
            vz: -2.965_895_685_402_375_6e-5 * DAYS_PER_YEAR,
            mass: 4.366_244_043_351_563e-5 * SOLAR_MASS,
        },
        Body {
            x: 1.537_969_711_485_091_1e1,
            y: -2.591_931_460_998_796_4e1,
            z: 1.792_587_729_503_711_8e-1,
            vx: 2.680_677_724_903_893_2e-3 * DAYS_PER_YEAR,
            vy: 1.628_241_700_382_423e-3 * DAYS_PER_YEAR,
            vz: -9.515_922_545_197_159e-5 * DAYS_PER_YEAR,
            mass: 5.151_389_020_466_114_5e-5 * SOLAR_MASS,
        },
    ]
}

fn offset_momentum(bodies: &mut [Body; 5]) {
    let mut px = 0.0;
    let mut py = 0.0;
    let mut pz = 0.0;
    for b in bodies.iter() {
        px += b.vx * b.mass;
        py += b.vy * b.mass;
        pz += b.vz * b.mass;
    }
    bodies[0].vx = -px / SOLAR_MASS;
    bodies[0].vy = -py / SOLAR_MASS;
    bodies[0].vz = -pz / SOLAR_MASS;
}

fn energy(bodies: &[Body; 5]) -> f64 {
    let mut e = 0.0;
    for i in 0..5 {
        let bi = bodies[i];
        e += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy + bi.vz * bi.vz);
        for bj in &bodies[(i + 1)..] {
            let dx = bi.x - bj.x;
            let dy = bi.y - bj.y;
            let dz = bi.z - bj.z;
            let dist = (dx * dx + dy * dy + dz * dz).sqrt();
            e -= (bi.mass * bj.mass) / dist;
        }
    }
    e
}

fn advance(bodies: &mut [Body; 5], dt: f64) {
    for i in 0..5 {
        for j in (i + 1)..5 {
            let dx = bodies[i].x - bodies[j].x;
            let dy = bodies[i].y - bodies[j].y;
            let dz = bodies[i].z - bodies[j].z;
            let dsq = dx * dx + dy * dy + dz * dz;
            let dist = dsq.sqrt();
            let mag = dt / (dsq * dist);
            let mi = bodies[i].mass * mag;
            let mj = bodies[j].mass * mag;
            bodies[i].vx -= dx * mj;
            bodies[i].vy -= dy * mj;
            bodies[i].vz -= dz * mj;
            bodies[j].vx += dx * mi;
            bodies[j].vy += dy * mi;
            bodies[j].vz += dz * mi;
        }
    }
    for b in bodies.iter_mut() {
        b.x += dt * b.vx;
        b.y += dt * b.vy;
        b.z += dt * b.vz;
    }
}

fn main() {
    let n: usize = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(20_000_000);

    let start = Instant::now();
    let mut bodies = initial_bodies();
    offset_momentum(&mut bodies);
    let e0 = energy(&bodies);
    for _ in 0..n {
        advance(&mut bodies, 0.01);
    }
    let e1 = energy(&bodies);
    let elapsed_ns = start.elapsed().as_nanos();

    println!("BENCH=nbody LANG=rust CHECKSUM={e0:.9},{e1:.9} INTERNAL_NS={elapsed_ns}");
}
