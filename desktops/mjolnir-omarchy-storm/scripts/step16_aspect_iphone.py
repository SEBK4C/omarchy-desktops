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
    ("Magenta", 0, False, ((.125, .52), (.19, .453), (.097, .37), (.179, .29),
                            (.083, .21), (.18, .11), (.105, -.017)),
     ((.075, .35), (.042, .30), (.065, .225), (-.015, .18))),
    ("Coral", 0, True, ((.36, .51), (.292, .43), (.355, .33), (.283, .25),
                        (.37, .17), (.32, .09), (.42, -.017)),
     ((.29, .30), (.255, .245), (.285, .185), (.225, .13))),
    ("Violet", 3, False, ((.77, .52), (.853, .445), (.765, .36), (.861, .275),
                           (.754, .205), (.875, .115), (.704, -.017)),
     ((.86, .335), (.92, .275), (.89, .21), (.982, .155))),
)

IPHONE = Edition("iphone", 1320, 2868, 660, 105.0, .27,
                 .708, .945, .29, IPHONE_DESCENTS)


if __name__ == "__main__":
    main(IPHONE)
