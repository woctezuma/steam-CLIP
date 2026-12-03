import glob
import shutil
from pathlib import Path

from PIL import Image

INPUT_FILE_NAME = "original_vertical_steam_banners.tar"
OUTPUT_RESIZED_FOLDER = "resized_vertical_steam_banners"
LOCAL_DATA_FOLDER = "data/original_vertical_steam_banners/"
IMAGE_ROOT_NAME = "library_600x900"
IMAGE_EXTENSION = ".jpg"


def list_file_names(image_dir: str | None = None) -> list[str]:
    if image_dir is None:
        image_dir = LOCAL_DATA_FOLDER

    if not image_dir.endswith("/"):
        image_dir += "/"

    return glob.glob(image_dir + "*" + IMAGE_EXTENSION)


def get_app_id(file_name: str) -> str:
    return Path(file_name).name.replace(IMAGE_EXTENSION, "")


def get_fname(app_id: str, image_dir: str = LOCAL_DATA_FOLDER) -> str:
    return image_dir + str(app_id) + IMAGE_EXTENSION


def get_steamdb_url(file_name: str | None = None, app_id: str | None = None) -> str:
    if app_id is None:
        app_id = get_app_id(file_name)
    return f"https://steamdb.info/app/{app_id}"


def get_url(file_name: str | None = None, app_id: str | None = None) -> str:
    if app_id is None:
        app_id = get_app_id(file_name)
    return f"https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/{IMAGE_ROOT_NAME}{IMAGE_EXTENSION}"


def save_app_ids_to_file(output_file_name: str, image_dir: str | None = None) -> None:
    file_names = list_file_names(image_dir)
    app_ids = sorted((get_app_id(f) for f in file_names), key=int)
    print(f"#appIDs = {len(app_ids)}")
    with open(output_file_name, "w") as f:
        f.write("\n".join(app_ids))


def detect_issues_with_images(
    file_names: list[str],
    check_blank: bool = False,
    check_image_size: bool = True,
    check_channels: bool = True,
    verbose: bool = True,
) -> tuple[list[str], dict[str, list[str]], dict[tuple[int, int], list[str]]]:
    app_ids_with_blank_image: list[str] = []
    channels_map: dict[str, list[str]] = {}
    size_map: dict[tuple[int, int], list[str]] = {}

    for i, f in enumerate(file_names, start=1):
        app_id = get_app_id(f)
        img = Image.open(f)

        if check_blank:
            extrema = img.convert("L").getextrema()
            if extrema[0] == extrema[1]:
                app_ids_with_blank_image.append(app_id)

        if check_image_size:
            sz = img.size
            size_map.setdefault(sz, []).append(app_id)

        if check_channels:
            channels_as_str = "".join(img.getbands())
            channels_map.setdefault(channels_as_str, []).append(app_id)

        if verbose and i % 1000 == 0:
            print(f"{i}/{len(file_names)}")

    return app_ids_with_blank_image, channels_map, size_map


def remove_app_ids(
    file_names: list[str],
    folder_other: str,
    app_ids_to_remove: list[str],
) -> None:
    for f in file_names:
        app_id = get_app_id(f)
        if app_id in app_ids_to_remove:
            input_file_name = f
            output_file_name = f"{folder_other}/{app_id}{IMAGE_EXTENSION}"
            if Path(input_file_name).exists():
                shutil.move(input_file_name, output_file_name)

    save_app_ids_to_file(f"{folder_other}.txt", image_dir=folder_other)
