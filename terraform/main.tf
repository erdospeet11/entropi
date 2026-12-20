locals {
  api_rebuild = sha1(join("", concat(
    [
      filesha1("${local.repo_root}/Dockerfile"),
      filesha1("${local.repo_root}/.dockerignore"),
      filesha1("${local.repo_root}/backend/requirements.txt"),
    ],
    [for file in fileset(local.repo_root, "backend/**") : filesha1("${local.repo_root}/${file}") if !endswith(file, ".pyc") && !strcontains(file, "__pycache__")],
    [for file in fileset(local.repo_root, "prompts/**") : filesha1("${local.repo_root}/${file}")],
  )))

  llama_rebuild = sha1(join("", [
    filesha1("${local.repo_root}/Dockerfile"),
    filesha1("${local.repo_root}/.dockerignore"),
    filesha1("${local.repo_root}/backend/turn_payload.gbnf"),
  ]))
}

resource "podman_network" "entropi" {
  name   = "entropi"
  driver = "bridge"
}

resource "podman_volume" "chroma" {
  name = "entropi-chroma"
}

resource "podman_image" "api" {
  name         = "localhost/entropi-api:local"
  keep_locally = true

  build {
    context    = local.repo_root
    dockerfile = "Dockerfile"
    target     = "api"
  }

  triggers = {
    source = local.api_rebuild
  }
}

resource "podman_image" "llama" {
  name         = "localhost/entropi-llama:local"
  keep_locally = true

  build {
    context    = local.repo_root
    dockerfile = "Dockerfile"
    target     = "llama"
  }

  triggers = {
    source = local.llama_rebuild
  }
}

resource "podman_container" "llama" {
  name    = "entropi-llama"
  image   = podman_image.llama.image_id
  restart = "unless-stopped"

  ports {
    ip       = "127.0.0.1"
    internal = 8080
    external = var.llama_port
  }

  volumes {
    host_path      = local.models_dir
    container_path = "/models"
    read_only      = true
  }

  networks_advanced {
    name    = podman_network.entropi.name
    aliases = ["llama"]
  }

  healthcheck {
    test         = ["CMD", "curl", "-fsS", "http://127.0.0.1:8080/health"]
    interval     = "10s"
    timeout      = "3s"
    retries      = 6
    start_period = "20s"
  }
}

resource "podman_container" "api" {
  name    = "entropi-api"
  image   = podman_image.api.image_id
  restart = "unless-stopped"

  env = [
    "LLAMA_BASE_URL=http://llama:8080",
  ]

  ports {
    ip       = "127.0.0.1"
    internal = 8000
    external = var.api_port
  }

  volumes {
    volume_name    = podman_volume.chroma.name
    container_path = "/app/.chroma"
  }

  networks_advanced {
    name    = podman_network.entropi.name
    aliases = ["api"]
  }

  healthcheck {
    test         = ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/')"]
    interval     = "10s"
    timeout      = "3s"
    retries      = 6
    start_period = "10s"
  }

  depends_on = [podman_container.llama]
}
