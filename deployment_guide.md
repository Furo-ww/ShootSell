# Deployment Guide - AI Jewelry Generator Pro

## 🌐 Web Version Deployment (SaaS)

### Prerequisites
- Node.js 18+
- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- AWS Account (for S3, CloudFront)
- Docker & Docker Compose

### 1. Environment Setup

```bash
# Clone repository
git clone <repo-url>
cd ai-jewelry-generator

# Backend setup
cd website_version
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup
cd frontend
npm install
npm run build

# Environment variables
cp .env.example .env
# Edit .env with your configurations
```

### 2. Database Setup

```sql
-- Create PostgreSQL database
CREATE DATABASE jewelry_generator;

-- Run migrations
cd website_version
alembic upgrade head
```

### 3. Docker Deployment

```yaml
# docker-compose.yml
version: '3.8'
services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/jewelry_generator
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis
  
  db:
    image: postgres:13
    environment:
      - POSTGRES_DB=jewelry_generator
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:6-alpine
  
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/ssl

volumes:
  postgres_data:
```

### 4. Kubernetes Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: jewelry-generator-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: jewelry-generator-api
  template:
    metadata:
      labels:
        app: jewelry-generator-api
    spec:
      containers:
      - name: api
        image: jewelry-generator:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: database-url
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
```

### 5. AWS Infrastructure (Terraform)

```hcl
# terraform/main.tf
provider "aws" {
  region = var.aws_region
}

# S3 Bucket for image storage
resource "aws_s3_bucket" "jewelry_images" {
  bucket = "jewelry-generator-images"
  
  versioning {
    enabled = true
  }
}

# CloudFront CDN
resource "aws_cloudfront_distribution" "cdn" {
  origin {
    domain_name = aws_s3_bucket.jewelry_images.bucket_domain_name
    origin_id = "S3-jewelry-images"
  }
  
  default_cache_behavior {
    target_origin_id = "S3-jewelry-images"
    viewer_protocol_policy = "redirect-to-https"
    min_ttl = 0
    default_ttl = 3600
    max_ttl = 86400
  }
}

# RDS Database
resource "aws_db_instance" "postgres" {
  identifier = "jewelry-generator-db"
  engine     = "postgres"
  instance_class = "db.t3.medium"
  allocated_storage = 100
  storage_type = "gp2"
  
  username = var.db_username
  password = var.db_password
}
```

### 6. CI/CD Pipeline

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Run tests
      run: |
        python -m pytest tests/
        npm test
  
  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Build Docker image
      run: |
        docker build -t jewelry-generator:${{ github.sha }} .
    
  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
    - name: Deploy to Kubernetes
      run: |
        kubectl set image deployment/jewelry-generator-api \
          api=jewelry-generator:${{ github.sha }}
```

## 🖥️ Desktop Application Deployment

### 1. Requirements

```python
# requirements.txt
torch>=2.0.0
torchvision>=0.15.0
opencv-python>=4.8.0
Pillow>=10.0.0
numpy>=1.24.0
rembg>=2.0.0
segment-anything>=1.0
transformers>=4.30.0
diffusers>=0.18.0
accelerate>=0.20.0
```

### 2. PyInstaller Build Script

```python
# build.py
import PyInstaller.__main__

PyInstaller.__main__.run([
    'src/main.py',
    '--onefile',
    '--windowed',
    '--name=AI Jewelry Generator Pro',
    '--icon=resources/icon.ico',
    '--add-data=resources;resources',
    '--add-data=models;models',
    '--hidden-import=torch',
    '--hidden-import=cv2',
    '--hidden-import=PIL',
    '--hidden-import=rembg',
    '--hidden-import=segment_anything'
])
```

### 3. Auto-updater Implementation

```python
# src/updater.py
import requests
import os
import subprocess
import sys
from pathlib import Path

class AutoUpdater:
    def __init__(self, current_version, api_url):
        self.current_version = current_version
        self.api_url = api_url
    
    def check_for_updates(self):
        """Check if updates are available"""
        try:
            response = requests.get(f"{self.api_url}/version")
            latest_version = response.json()['version']
            
            if self._is_newer_version(latest_version, self.current_version):
                return True, latest_version
            return False, None
        except Exception as e:
            print(f"Update check failed: {e}")
            return False, None
    
    def download_update(self, version):
        """Download update package"""
        download_url = f"{self.api_url}/download/{version}"
        
        response = requests.get(download_url, stream=True)
        update_file = f"update_{version}.exe"
        
        with open(update_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return update_file
    
    def install_update(self, update_file):
        """Install update and restart"""
        # Create update script
        update_script = f"""
        @echo off
        timeout /t 2 /nobreak > nul
        move "{update_file}" "AI Jewelry Generator Pro_new.exe"
        del "AI Jewelry Generator Pro.exe"
        ren "AI Jewelry Generator Pro_new.exe" "AI Jewelry Generator Pro.exe"
        start "" "AI Jewelry Generator Pro.exe"
        del "%~f0"
        """
        
        with open("update.bat", "w") as f:
            f.write(update_script)
        
        # Start update script and exit
        subprocess.Popen(["update.bat"], shell=True)
        sys.exit(0)
    
    def _is_newer_version(self, latest, current):
        """Compare version strings"""
        latest_parts = [int(x) for x in latest.split('.')]
        current_parts = [int(x) for x in current.split('.')]
        
        for l, c in zip(latest_parts, current_parts):
            if l > c:
                return True
            elif l < c:
                return False
        
        return len(latest_parts) > len(current_parts)
```

### 4. Installer Creation (Inno Setup)

```inno
; installer.iss
[Setup]
AppName=AI Jewelry Generator Pro
AppVersion=2.0.0
DefaultDirName={pf}\AI Jewelry Generator Pro
DefaultGroupName=AI Jewelry Generator Pro
OutputDir=installer
OutputBaseFilename=jewelry-generator-pro-setup

[Files]
Source: "dist\AI Jewelry Generator Pro.exe"; DestDir: "{app}"
Source: "resources\*"; DestDir: "{app}\resources"; Flags: recursesubdirs
Source: "models\*"; DestDir: "{app}\models"; Flags: recursesubdirs

[Icons]
Name: "{group}\AI Jewelry Generator Pro"; Filename: "{app}\AI Jewelry Generator Pro.exe"
Name: "{commondesktop}\AI Jewelry Generator Pro"; Filename: "{app}\AI Jewelry Generator Pro.exe"

[Registry]
Root: HKLM; Subkey: "SOFTWARE\AI Jewelry Generator Pro"; ValueType: string; ValueName: "InstallPath"; ValueData: "{app}"
```

### 5. Code Signing

```bash
# Sign the executable
signtool sign /f certificate.pfx /p password /t http://timestamp.digicert.com "AI Jewelry Generator Pro.exe"
```

## 🚀 Performance Optimization

### Web Version

```python
# Redis caching
import redis

redis_client = redis.Redis(host='redis', port=6379, db=0)

@cache_with_redis(ttl=3600)
def generate_images(image_paths, description):
    # Generation logic
    pass

# Async processing with Celery
from celery import Celery

celery_app = Celery('jewelry_generator')

@celery_app.task
def process_generation_task(generation_id, image_paths, description):
    # Background processing
    pass
```

### Desktop Version

```python
# GPU optimization
import torch

if torch.cuda.is_available():
    torch.cuda.empty_cache()
    torch.backends.cudnn.benchmark = True

# Model quantization for faster inference
quantized_model = torch.quantization.quantize_dynamic(
    model, {torch.nn.Linear}, dtype=torch.qint8
)

# Parallel processing
from concurrent.futures import ThreadPoolExecutor

def process_images_parallel(images, batch_size=4):
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = []
        for i in range(0, len(images), batch_size):
            batch = images[i:i+batch_size]
            future = executor.submit(process_batch, batch)
            futures.append(future)
        
        results = [f.result() for f in futures]
    return results
```

## 📊 Monitoring & Analytics

### Web Version

```python
# Prometheus metrics
from prometheus_client import Counter, Histogram, Gauge

GENERATION_COUNTER = Counter('generations_total', 'Total generations')
GENERATION_TIME = Histogram('generation_duration_seconds', 'Generation duration')
ACTIVE_USERS = Gauge('active_users', 'Active users')

# Logging with ELK stack
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            'timestamp': self.formatTime(record),
            'level': record.levelname,
            'message': record.getMessage(),
            'module': record.module
        }
        return json.dumps(log_obj)
```

### Desktop Version

```python
# Local analytics
import analytics
import uuid

class DesktopAnalytics:
    def __init__(self):
        self.user_id = self._get_or_create_user_id()
    
    def track_generation(self, processing_time, quality_score):
        analytics.track('generation_completed', {
            'user_id': self.user_id,
            'processing_time': processing_time,
            'quality_score': quality_score,
            'timestamp': time.time()
        })
    
    def _get_or_create_user_id(self):
        # Generate or retrieve user ID from local storage
        pass
```

## 🔒 Security Considerations

### Web Version
- HTTPS enforcement
- Rate limiting
- Input validation
- SQL injection prevention
- XSS protection
- File upload security

### Desktop Version
- Code signing
- Sandboxing
- Local data encryption
- Update verification
- Input validation

## 📱 Mobile Integration

### React Native App

```javascript
// Mobile app integration
import { launchImageLibrary } from 'react-native-image-picker';

const uploadImages = async () => {
  const result = await launchImageLibrary({
    mediaType: 'photo',
    selectionLimit: 10
  });
  
  if (result.assets) {
    const formData = new FormData();
    result.assets.forEach((asset, index) => {
      formData.append(`images`, {
        uri: asset.uri,
        type: asset.type,
        name: asset.fileName
      });
    });
    
    const response = await fetch('/api/v2/generate', {
      method: 'POST',
      body: formData,
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });
    
    const data = await response.json();
    setResults(data);
  }
};
```

## 🎯 Scaling Strategy

### Horizontal Scaling
- Load balancer configuration
- Auto-scaling groups
- Database read replicas
- CDN optimization
- Microservices architecture

### Vertical Scaling
- GPU instance optimization
- Memory management
- Storage optimization
- Network bandwidth

This deployment guide provides comprehensive instructions for both web and desktop versions, including modern DevOps practices, security considerations, and performance optimization strategies.