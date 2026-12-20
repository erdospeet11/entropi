provider "podman" {
  host = "unix:///run/user/${var.podman_uid}/podman/podman.sock"
}
