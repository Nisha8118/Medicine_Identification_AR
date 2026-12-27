import numpy as np
from PIL import Image, ImageOps
from skimage.feature import hog
from skimage.color import rgb2gray


def open_bounded_rgb(image_path, max_dim=1024):
    """
    Open an image and return (exif_transposed_rgb_pil, orig_width, orig_height)
    while bounding decoded dimensions to max_dim BEFORE exif_transpose/convert
    so high-megapixel phone uploads cannot spike RAM on constrained containers.
    """
    with Image.open(image_path) as im:
        orig_w, orig_h = im.size
        try:
            orient = im.getexif().get(0x0112, 1)
            if orient in (5, 6, 7, 8):
                orig_w, orig_h = orig_h, orig_w
        except Exception:
            pass
        if max_dim and max(im.size) > max_dim:
            im.thumbnail((max_dim, max_dim), Image.Resampling.BILINEAR)
        rgb = ImageOps.exif_transpose(im).convert("RGB")
        return rgb, int(orig_w), int(orig_h)


def extract_features_from_rgb(rgb_im):
    """Extract normalized 128x128 HOG (8100-D) + 16-bin per-channel RGB histogram (48-D) from an RGB PIL Image."""
    im = rgb_im.resize((128, 128), Image.Resampling.BILINEAR)
    image = np.asarray(im)

    gray = rgb2gray(image)

    hog_features = hog(
        gray,
        orientations=9,
        pixels_per_cell=(8, 8),
        cells_per_block=(2, 2),
    )

    color_features = []
    for i in range(3):
        hist = np.histogram(
            image[:, :, i],
            bins=16,
            range=(0, 256),
            density=True,
        )[0]
        color_features.extend(hist)

    return np.concatenate([hog_features, color_features])


def extract_features(image_path):
    """Extract normalized 128x128 HOG (8100-D) + 16-bin per-channel RGB histogram (48-D)."""
    rgb_im, _, _ = open_bounded_rgb(image_path, max_dim=1024)
    return extract_features_from_rgb(rgb_im)