#!/usr/bin/env python3
"""Derive the targeted benchmark from the frozen Stage 3 implementation."""

from pathlib import Path

stage = Path(__file__).resolve().parent / "harness" / "stage3"
source = (stage / "encode_bench.cpp").read_text()


def replace_once(old, new):
    global source
    if source.count(old) != 1:
        raise ValueError(f"Unexpected benchmark source near {old!r}")
    source = source.replace(old, new, 1)


replace_once(
    "    for(int m:{0,1,2,3,4,5,6}){auto r=run(m);validate(m,r);}",
    """    Vec fast_reference;
    for (int mode : {1, 3, 4, 5}) {
        auto result = run(mode);
        validate(mode, result);
        if (mode == 3) fast_reference = dec;
    }""",
)
replace_once(
    "same_reference,payload_equal\\n",
    "same_reference,payload_equal,fast_fit_bitwise,fast_fit_changed_values,fast_fit_max_delta\\n",
)
replace_once(
    "std::array<int,7> order{0,1,2,3,4,5,6};",
    "std::array<int,3> order{3,4,5};",
)
replace_once("for(int j=0;j<7;j++)", "for(int j=0;j<3;j++)")
replace_once(
    "auto r=run(m);validate(m,r);const auto& t=r.t;",
    """auto r=run(m);validate(m,r);const auto& t=r.t;
            size_t changed = 0;
            double max_delta = 0;
            if (std::memcmp(dec.data(), fast_reference.data(), n * sizeof(float))) {
                for (size_t i = 0; i < n; ++i) {
                    if (std::memcmp(&dec[i], &fast_reference[i], sizeof(float)) != 0) {
                        ++changed;
                        max_delta = std::max(max_delta, std::abs(double(dec[i]) - fast_reference[i]));
                    }
                }
            }""",
)
replace_once(
    '<<r.payload_equal<<"\\n";',
    '<<r.payload_equal<<","<<(changed==0)<<","<<changed<<","<<max_delta<<"\\n";',
)
with (stage / "fresh_encode.cpp").open("x") as file:
    file.write(source)
