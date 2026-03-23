from setuptools import setup, find_namespace_packages

setup(
    name="cli-anything-spotify",
    version="0.1.0",
    description="CLI harness for Spotify on macOS — playback control, search, playlists",
    long_description=open("cli_anything/spotify/README.md").read(),
    long_description_content_type="text/markdown",
    author="cli-anything",
    python_requires=">=3.9",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    install_requires=[
        "click>=8.0",
        "spotipy>=2.22",
        "rich>=13.0",
        "prompt_toolkit>=3.0",
        "requests>=2.28",
    ],
    entry_points={
        "console_scripts": [
            "cli-anything-spotify=cli_anything.spotify.spotify_cli:main",
        ],
    },
    classifiers=[
        "Environment :: Console",
        "Operating System :: MacOS",
        "Programming Language :: Python :: 3",
        "Topic :: Multimedia :: Sound/Audio",
    ],
)
