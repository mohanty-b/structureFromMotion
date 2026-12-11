



dir_txt="D:/datasets/image_preprocessing/01_remove_border/penarth_head_to_cold_knap/penarth_head_to_cold_knap_2.txt"

add_padding_prt_dir="D:/datasets/image_preprocessing/04_add_padding/penarth_head_to_cold_knap/"
odm_prt_dir="D:/OpenDroneMap/"

for dir in $(cat $dir_txt); do
    echo "Processing folder: $dir"
    padding_dir="$add_padding_prt_dir$dir/"
    echo "Padding data folder: $padding_dir"
    # check if the folder exists
    if [ ! -d "$padding_dir" ]; then
        echo "Folder $padding_dir does not exist. Skipping."
        continue
    fi
    # check if the folder is empty
    if [ -z "$(ls -A "$padding_dir")" ]; then
        echo "Folder $padding_dir is empty. Skipping."
        continue
    fi
    odm_dir="$odm_prt_dir$dir/"
    echo "Creating ODM folder: $odm_dir"
    if [ ! -d "$odm_dir" ]; then
        mkdir -p "$odm_dir"
    fi
    # copy the images from the padding folder to the odm folder
    src="${padding_dir%/}"

    find "$src" -mindepth 1 | while IFS= read -r item; do
        rel="${item#$src/}"
        renamed="${rel// /_}"
        target="$odm_dir/$renamed"

        if [ -d "$item" ]; then
            mkdir -p "$target"
        else
            mkdir -p "$(dirname "$target")"
            echo "Copying $item to $target"
            cp -p "$item" "$target"
        fi
    done
done
