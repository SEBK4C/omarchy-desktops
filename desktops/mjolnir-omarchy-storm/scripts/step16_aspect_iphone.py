"""Reframe the original 16:9 Mjölnir scene for an iPhone lock screen.

Use Blender background mode with -P this script and -- --preview or
-- --save. Open the saved iPhone scene and use -- --render for the full
PNG. The framing and GPU render helpers are shared with step 15.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from step15_aspect_16x10_4k import Edition, main


IPHONE_DESCENTS = (
    ("Magenta", 0, False, ((.135, .57), (.18, .483), (.114, .40), (.156, .322), (.124, .254))),
    ("Coral", 0, True, ((.377, .564), (.333, .48), (.366, .40), (.312, .32), (.34, .234))),
    ("Violet", 3, False, ((.79, .58), (.754, .495), (.825, .414), (.778, .347), (.833, .271))),
)

IPHONE = Edition("iphone", 1320, 2868, 660, 105.0, .27,
                 .708, .945, .29, IPHONE_DESCENTS)


if __name__ == "__main__":
    main(IPHONE)
