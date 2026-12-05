# Strategy

The judge picks the cuter puppy at first glance, then craft, then
originality. So the image is built around baby-schema triggers at maximum
size: a huge tilted head filling most of the frame, oversized glossy eyes
set low on the face with big white highlights and amber glow, a tiny
heart-shaped nose, a tongue blep, pink blush, and front paws raised to
the chin with pink toe beans and pads facing the viewer.

Originality comes from the specific character and scene rather than a
generic puppy: a caramel patch over one eye, a coral bow on one floppy
ear, a mint polka-dot cushion with paw-print pattern, a faint pastel
rainbow arching behind the head, butterflies, daisies and floating
hearts on a warm peach sky.

Craft: everything is drawn with anti-aliased signed-distance primitives
(ellipses, capsules, implicit hearts) rasterised in pure Python stdlib,
with soft layered shading, outlines under major shapes, and a hand-rolled
PNG encoder. The render was iterated over several rounds, viewing each
result and fixing anatomy and composition problems (leg length, patch
size, rainbow placement, tail removal) until it read as cute at a glance.
