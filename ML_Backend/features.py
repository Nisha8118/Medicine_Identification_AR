import numpy as np
from PIL import Image, ImageOps
from skimage.feature import hog
from skimage.color import rgb2gray


def extract_features(image_path):
    """Extract normalized 128x128 HOG (8100-D) + 16-bin per-channel RGB histogram (48-D)."""
    with Image.open(image_path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = im.resize((128, 128), Image.Resampling.BILINEAR)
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