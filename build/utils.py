"""Utilities for image publishing."""

import os
from pathlib import Path

import requests
from python_on_whales import DockerClient
from steam.client import SteamClient
from steam.core.cm import CMClient


def get_podman_client() -> DockerClient:
    """Return the Python on Whales client configured for Podman.

    If the PODMAN_CONNECTION environment variable is set, the client uses
    that Podman system connection. This way a remote Podman host can build
    the linux/amd64 image, e.g. when working on an arm64 machine where
    steamcmd (a 32-bit x86 binary) cannot be emulated.

    :return:
    """
    client_call: list[str] = ["podman"]
    podman_connection: str | None = os.environ.get("PODMAN_CONNECTION")
    if podman_connection:
        client_call += ["--connection", podman_connection]
    return DockerClient(client_call=client_call, client_type="podman")


def get_context() -> Path:
    """Return Docker build context.

    :return:
    """
    return Path(__file__).parent.resolve()


def get_image_reference(
    registry: str,
    tag: str,
) -> str:
    """Return image reference.

    :param registry:
    :param image_version:
    :return:
    """
    reference: str = f"{registry}/pfeiffermax/rust-game-server:{tag}"
    return reference


def get_rust_build_id() -> str:
    """Pull the Rust server's build ID using the Steam Client.

    :return:
    """
    client = SteamClient(protocol=CMClient.PROTOCOL_WEBSOCKET)
    client.verbose_debug = False

    print("Connecting to Steam using WebSocket...")
    login_result = client.anonymous_login()

    if not client.logged_on:
        raise RuntimeError(f"Steam anonymous login failed: {login_result}")

    print("Connected to Steam successfully.")
    print("Requesting Rust product information...")

    info: dict = client.get_product_info(
        apps=[258550],
        timeout=30,
    )

    build_id: str = info["apps"][258550]["depots"]["branches"]["public"]["buildid"]

    print(f"Rust build ID: {build_id}")

    return build_id


def tag_exists(build_id: str) -> bool:
    """Pull tag data from Docker Hub and check if tag with this build_id already exists.

    :param build_id:
    :return:
    """
    response = requests.get(
        "https://hub.docker.com/v2/namespaces/pfeiffermax/repositories/rust-game-server/tags"
    )
    response.raise_for_status()
    tags: dict = response.json()["results"]
    matching_tags: list[dict] = [tag for tag in tags if (build_id in tag["name"])]
    if matching_tags:
        return True
    else:
        return False


def create_tag(build_id: str) -> str:
    """Create the Docker image tag.

    :param build_id:
    :return:
    """
    return f"build-{build_id}"


def get_oxide_context() -> Path:
    """Return Docker build context.

    :return:
    """
    return Path(__file__).parent.resolve() / "oxide"


def get_oxide_build_id() -> str:
    """Pull the latest Oxide build ID via GitHub RestAPI.

    See: https://docs.github.com/en/rest/releases/releases?apiVersion=2022-11-28#get-the-latest-release

    :return:
    """
    response = requests.get(
        "https://api.github.com/repos/OxideMod/Oxide.Rust/releases/latest"
    )
    response.raise_for_status()
    build_id: str = response.json()["tag_name"]
    return build_id


def oxide_zip_file_url(build_id: str) -> str:
    """Get the latest Oxide release URL.

    See: https://docs.github.com/en/rest/releases/releases?apiVersion=2022-11-28#get-a-release-by-tag-name

    :return:
    """
    response = requests.get(
        f"https://api.github.com/repos/OxideMod/Oxide.Rust/releases/tags/{build_id}"
    )
    response.raise_for_status()
    asset_list: list[dict] = response.json()["assets"]
    zip_file_url: str = [  # noqa: RUF015
        item for item in asset_list if item["name"] == "Oxide.Rust-linux.zip"
    ][0]["browser_download_url"]
    return zip_file_url


def create_oxide_tag(build_id: str) -> str:
    """Create the Docker image tag for Oxide build.

    :param build_id:
    :return:
    """
    return f"oxide-build-{build_id}"
