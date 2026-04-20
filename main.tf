provider "google" {
  project = var.gcp_project
  region  = var.gcp_region
  zone    = "${var.gcp_region}-a"
}

# --- VPC & Firewall ---
resource "google_compute_network" "vpc_network" {
  name                    = "cross-cloud-secondary-vpc"
  auto_create_subnetworks = true
}

resource "google_compute_firewall" "allow_web" {
  name    = "allow-web-traffic"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["80", "8000"]
  }

  source_ranges = ["0.0.0.0/0"]
}

# --- Secondary Compute Instance ---
resource "google_compute_instance" "secondary_web" {
  name         = "gcp-secondary-app"
  machine_type = "e2-micro"

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-11"
    }
  }

  network_interface {
    network = google_compute_network.vpc_network.name
    access_config {
      // Ephemeral public IP
    }
  }

  metadata_startup_script = <<-EOF
                            #!/bin/bash
                            apt-get update
                            apt-get install -y docker.io
                            systemctl start docker
                            systemctl enable docker
                            docker run -d -p 8000:8000 -e CLOUD_PROVIDER="GCP Secondary" my-cross-cloud-app:latest
                            EOF
}
