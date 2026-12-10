#!/usr/bin/env python3
"""
TEST D: Cloud/DevOps Deployment - Kubernetes Manifests
Tests cloud and DevOps tools for Docker builds and K8s deployments.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from execution.sandbox import SandboxManager, ResourceLimits
from tools.registry import ToolRegistry
from tools.cloud_devops import DockerTool, KubernetesTool, TerraformTool, CICDTool


async def test_d_cloud_devops():
    """Test D: Cloud/DevOps Deployment for Kubernetes."""
    print("=" * 60)
    print("TEST D: Cloud/DevOps Deployment - Kubernetes")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir) / "k8s_app"
        project_root.mkdir()

        # Create a simple Python web app
        (project_root / "app.py").write_text('''
from flask import Flask, jsonify
import os

app = Flask(__name__)

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "test-app"})

@app.route("/")
def index():
    return jsonify({"message": "Hello from NEURON test app!", "version": "1.0.0"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
''')

        (project_root / "requirements.txt").write_text("flask==3.0.0\n")

        # Create Dockerfile
        (project_root / "Dockerfile").write_text('''
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8080
CMD ["python", "app.py"]
''')

        # Create docker-compose.yml
        (project_root / "docker-compose.yml").write_text('''
version: "3.8"
services:
  app:
    build: .
    ports:
      - "8080:8080"
    environment:
      - PORT=8080
''')

        # Create Kubernetes manifests
        k8s_dir = project_root / "k8s"
        k8s_dir.mkdir()

        (k8s_dir / "deployment.yaml").write_text('''
apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-app
  labels:
    app: test-app
spec:
  replicas: 2
  selector:
    matchLabels:
      app: test-app
  template:
    metadata:
      labels:
        app: test-app
    spec:
      containers:
      - name: test-app
        image: test-app:latest
        ports:
        - containerPort: 8080
        env:
        - name: PORT
          value: "8080"
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "256Mi"
            cpu: "200m"
''')

        (k8s_dir / "service.yaml").write_text('''
apiVersion: v1
kind: Service
metadata:
  name: test-app-service
spec:
  selector:
    app: test-app
  ports:
  - port: 80
    targetPort: 8080
  type: ClusterIP
''')

        # Create Terraform config
        terraform_dir = project_root / "terraform"
        terraform_dir.mkdir()

        (terraform_dir / "main.tf").write_text('''
terraform {
  required_version = ">= 1.0"
  required_providers {
    kubernetes = {
      source = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
  }
}

provider "kubernetes" {
  config_path = "~/.kube/config"
}

resource "kubernetes_deployment" "test_app" {
  metadata {
    name = "test-app"
    labels = {
      app = "test-app"
    }
  }
  spec {
    replicas = 2
    selector {
      match_labels = {
        app = "test-app"
      }
    }
    template {
      metadata {
        labels = {
          app = "test-app"
        }
      }
      spec {
        container {
          name  = "test-app"
          image = "test-app:latest"
          port {
            container_port = 8080
          }
          resources {
            limits = {
              memory = "256Mi"
              cpu    = "200m"
            }
            requests = {
              memory = "128Mi"
              cpu    = "100m"
            }
          }
        }
      }
    }
  }
}
''')

        print(f"\nProject created at: {project_root}")

        limits = ResourceLimits(cpu_time=60, memory_mb=1024, disk_mb=500)
        sandbox = SandboxManager(limits)
        registry = ToolRegistry()

        registry.register(DockerTool(sandbox))
        registry.register(KubernetesTool(sandbox))
        registry.register(TerraformTool(sandbox))
        registry.register(CICDTool(sandbox))

        print("\n--- Step 1: Docker Tool ---")
        docker_tool = registry.get("docker")
        result = await docker_tool.execute({
            "project_id": "test-app",
            "operation": "build",
            "working_dir": str(project_root),
            "image_name": "test-app",
            "tag": "latest",
            "build_args": {},
        })
        print(f"Docker tool: {json.dumps(result, indent=2)}")

        print("\n--- Step 2: Kubernetes Tool (dry-run) ---")
        k8s_tool = registry.get("kubernetes")
        result = await k8s_tool.execute({
            "project_id": "test-app",
            "operation": "apply",
            "manifests_dir": str(k8s_dir),
            "namespace": "default",
            "dry_run": True,
        })
        print(f"Kubernetes tool: {json.dumps(result, indent=2)}")

        print("\n--- Step 3: Terraform Tool ---")
        tf_tool = registry.get("terraform")
        result = await tf_tool.execute({
            "project_id": "test-app",
            "operation": "plan",
            "working_dir": str(terraform_dir),
        })
        print(f"Terraform tool: {json.dumps(result, indent=2)}")

    print("\n✅ TEST D COMPLETED: Cloud/DevOps deployment tools executed")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_d_cloud_devops())
    sys.exit(0 if success else 1)