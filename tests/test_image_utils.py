from PIL import Image

from steam_clip.image_utils import (
    LOCAL_DATA_FOLDER,
    detect_issues_with_images,
    get_app_id,
    get_fname,
    get_steamdb_url,
    get_url,
    list_file_names,
    remove_app_ids,
    save_app_ids_to_file,
)


def test_get_app_id():
    assert get_app_id("data/original_vertical_steam_banners/123.jpg") == "123"
    assert get_app_id("123.jpg") == "123"


def test_get_fname():
    assert get_fname(123) == LOCAL_DATA_FOLDER + "123.jpg"
    assert get_fname("123", image_dir="custom/") == "custom/123.jpg"


def test_get_steamdb_url():
    assert get_steamdb_url(app_id=123) == "https://steamdb.info/app/123"
    assert get_steamdb_url(file_name="123.jpg") == "https://steamdb.info/app/123"


def test_get_url():
    expected = "https://cdn.cloudflare.steamstatic.com/steam/apps/123/library_600x900.jpg"
    assert get_url(app_id=123) == expected
    assert get_url(file_name="123.jpg") == expected


def test_list_file_names(tmp_path):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    (image_dir / "1.jpg").touch()
    (image_dir / "2.jpg").touch()
    (image_dir / "3.txt").touch()

    file_names = list_file_names(str(image_dir))

    assert len(file_names) == 2
    assert all(f.endswith(".jpg") for f in file_names)


def test_save_app_ids_to_file(tmp_path):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    for app_id in ["10", "2", "1"]:
        (image_dir / f"{app_id}.jpg").touch()
    output_file = tmp_path / "app_ids.txt"

    save_app_ids_to_file(str(output_file), image_dir=str(image_dir))

    assert output_file.read_text().splitlines() == ["1", "2", "10"]


def test_remove_app_ids(tmp_path):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    folder_other = tmp_path / "other"
    folder_other.mkdir()
    for app_id in ["1", "2", "3"]:
        (image_dir / f"{app_id}.jpg").touch()
    file_names = list_file_names(str(image_dir))

    remove_app_ids(file_names, str(folder_other), app_ids_to_remove=["2"])

    assert sorted(p.name for p in image_dir.iterdir()) == ["1.jpg", "3.jpg"]
    assert sorted(p.name for p in folder_other.iterdir()) == ["2.jpg"]
    app_ids_file = tmp_path / "other.txt"
    assert app_ids_file.read_text().splitlines() == ["2"]


def test_detect_issues_with_images(tmp_path):
    blank_path = tmp_path / "1.jpg"
    Image.new("RGB", (8, 8), (0, 0, 0)).save(blank_path)
    gray_path = tmp_path / "2.jpg"
    Image.new("L", (4, 4), 128).save(gray_path)
    color_path = tmp_path / "3.jpg"
    image = Image.new("RGB", (8, 8), (0, 0, 0))
    image.putpixel((0, 0), (255, 255, 255))
    image.save(color_path)

    blank, channels_map, size_map = detect_issues_with_images(
        [str(blank_path), str(gray_path), str(color_path)],
        check_blank=True,
        verbose=False,
    )

    assert blank == ["1", "2"]
    assert channels_map == {"RGB": ["1", "3"], "L": ["2"]}
    assert size_map == {(8, 8): ["1", "3"], (4, 4): ["2"]}


def test_detect_issues_with_images_no_blank_check(tmp_path):
    blank_path = tmp_path / "1.jpg"
    Image.new("RGB", (8, 8), (0, 0, 0)).save(blank_path)

    blank, _, _ = detect_issues_with_images([str(blank_path)], check_blank=False, verbose=False)

    assert blank == []
