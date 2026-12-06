Box photos (static/img/box-*.jpg) are rendered from the item photos with headless Chrome:
copy static/img/*.jpg and _style.css into a work folder `W/boxes/`, then
`.venv/bin/python tools/box_photos/make_boxes.py W .` (the shop's own boxes) and
`.venv/bin/python tools/box_photos/make_old.py W .` (the imported boxes), resize the PNGs to 800×800 JPG.
