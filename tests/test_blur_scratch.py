"""Glass surfaces of different sizes do not make each other reallocate the shared blur target."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HEADER = Path(__file__).resolve().parents[1]/'modules/quickintosh/compositor/blur-scratch.hpp'
COMPILER = shutil.which('c++') or shutil.which('g++')
PROGRAM = '''
#include "blur-scratch.hpp"
#include <cstdio>
#include <memory>
#include <utility>
#include <vector>
static int allocations = 0, live = 0;
struct Target {
    int w = 0, h = 0, f = 0;
    Target() { ++live; }
    ~Target() { --live; }
};
using Handle = std::shared_ptr<Target>;
// What blurBackground() does with the target it is given.
static Target* blur(Handle& target, int w, int h, int f) {
    if (!target) target = std::make_shared<Target>();
    if (target->w != w || target->h != h || target->f != f) { target->w = w; target->h = h; target->f = f; ++allocations; }
    return target.get();
}
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "line %d: %s\\n", __LINE__, #x); return 1; } } while (0)
int main() {
    const std::vector<std::pair<int, int>> surfaces = {{1920, 40}, {700, 90}, {400, 120}};
    {   // one shared target, as before
        Handle one;
        for (int frame = 0; frame < 600; ++frame)
            for (auto [w, h] : surfaces) blur(one, w, h, 1);
        std::printf("one target: %d allocations in 600 frames\\n", allocations);
        CHECK(allocations == 1800);
    }
    allocations = 0;
    {
        CBlurScratch<Handle, int> pool;
        for (int frame = 0; frame < 600; ++frame)
            for (auto [w, h] : surfaces) {
                auto* target = blur(pool.pick(w, h, 1), w, h, 1);
                CHECK(target->w == w && target->h == h && target->f == 1);
            }
        std::printf("per size: %d allocations in 600 frames\\n", allocations);
        CHECK(allocations == 3 && live == 3);
        // The same size in another format (HDR) is another target.
        blur(pool.pick(1920, 40, 2), 1920, 40, 2);
        CHECK(allocations == 4 && live == 4);
        // A surface being resized cannot grow the pool past its slots or evict the steady ones.
        const int before = allocations;
        for (int frame = 0; frame < 200; ++frame) {
            blur(pool.pick(500 + frame, 300, 1), 500 + frame, 300, 1);
            for (auto [w, h] : surfaces) blur(pool.pick(w, h, 1), w, h, 1);
            CHECK(live <= 8);
        }
        CHECK(allocations == before + 200);
        // Targets nobody uses any more are freed.
        for (int frame = 0; frame < 300; ++frame) blur(pool.pick(400, 120, 1), 400, 120, 1);
        CHECK(live == 1);
    }
    CHECK(live == 0);
    return 0;
}
'''


@unittest.skipUnless(COMPILER, 'C++ compiler required')
class BlurScratch(unittest.TestCase):
    def test_reuses_one_target_per_size(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)/'test.cpp'
            source.write_text(PROGRAM)
            subprocess.run([COMPILER, '-std=c++20', '-Wall', '-Werror', '-I', str(HEADER.parent), str(source), '-o', directory+'/test'], check=True)
            result = subprocess.run([directory+'/test'], capture_output=True, text=True, timeout=20)
            print(result.stdout, end='')
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
