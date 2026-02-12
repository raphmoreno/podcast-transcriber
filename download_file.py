#!/usr/bin/env python3
import gdown
import os

def download_file(url, destination):
    # Use gdown to download the file
    gdown.download(url, destination, quiet=False, fuzzy=True)

if __name__ == "__main__":
    # Prompt the user for the Google Drive file URL
    url = input("Please provide the Google Drive file URL: ")

    # Set the output filename
    output_filename = "episode"

    # Download the file
    download_file(url, output_filename)

    print(f"\n✅  Saved to {os.path.abspath(output_filename)}")