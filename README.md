# Docker Prune Scheduler 🐳🧹

Automated Docker resource cleanup daemon. Schedule automatic cleanup of unused Docker images, containers, volumes, and networks with customizable retention policies.

## Features

- ⏰ **Scheduling**: Schedule cleanup jobs using cron expressions
- 🎯 **Retention Policies**: Set custom retention periods for different resource types
- 👀 **Dry-Run Preview**: See what would be deleted before actually deleting
- 📊 **Status Monitoring**: View schedule and last run information
- 🔧 **Flexible Configuration**: Per-resource retention settings

## Installation

### Prerequisites

- Python 3.8+
- Docker installed and running
- Docker Python SDK

### Install

```bash
# Clone or download this repository
cd docker-prune-scheduler

# Install dependencies
pip install -r requirements.txt

# Make executable (optional)
chmod +x docker_prune_scheduler.py

# Or install as a CLI tool
ln -s $(pwd)/docker_prune_scheduler.py ~/.local/bin/docker-prune
```

## Usage

### Schedule Cleanup

```bash
# Schedule daily cleanup at 2 AM
docker-prune schedule "0 2 * * *"

# Schedule every Sunday at midnight
docker-prune schedule "0 0 * * 0"

# Schedule every 6 hours
docker-prune schedule "0 */6 * * *"
```

### Preview Cleanup (Dry-Run)

```bash
# Preview what would be removed
docker-prune run --dry-run
```

### Run Cleanup Manually

```bash
# Execute cleanup immediately
docker-prune run
```

### Check Status

```bash
# Show current schedule and status
docker-prune status
```

### Configure Retention Policies

```bash
# Set image retention to 7 days
docker-prune config --images 7d

# Set container retention to 24 hours
docker-prune config --containers 24h

# Set volume retention to 30 days
docker-prune config --volumes 30d

# Enable dry-run mode (preview only, never delete)
docker-prune config --dry-run

# Disable scheduling
docker-prune config --disable

# Re-enable scheduling
docker-prune config --enable
```

## Configuration

Configuration is stored in `~/.docker-prune-scheduler/config.json`:

```json
{
  "schedule": "0 2 * * *",
  "retention": {
    "images": {
      "min_age": "7d",
      "dangling": true
    },
    "containers": {
      "min_age": "24h",
      "stopped": true
    },
    "volumes": {
      "min_age": "7d",
      "unused": true
    },
    "networks": {
      "unused": true
    }
  },
  "dry_run": false,
  "enabled": true
}
```

## Retention Policy Examples

- `1h` - Keep resources from the last hour
- `24h` - Keep resources from the last day
- `7d` - Keep resources from the last week
- `30d` - Keep resources from the last month

## What Gets Cleaned

By default, the scheduler cleans:

- **Dangling images**: Untagged images
- **Stopped containers**: Containers with status "exited"
- **Unused volumes**: Volumes not referenced by any container
- **Unused networks**: Networks not referenced by any container

## Logs

Schedule logs are stored in `~/.docker-prune-scheduler/schedule.log`.

## Uninstall

```bash
# Remove cron job
docker-prune schedule ""  # Empty string removes the job

# Or manually:
crontab -e  # Remove the line marked "# Docker Prune Scheduler"

# Remove config and logs
rm -rf ~/.docker-prune-scheduler
```

## Example Workflow

```bash
# 1. Install
pip install -r requirements.txt

# 2. Preview first (safe!)
docker-prune run --dry-run

# 3. Customize retention
docker-prune config --images 3d
docker-prune config --containers 12h

# 4. Schedule daily cleanup
docker-prune schedule "0 3 * * *"

# 5. Check status
docker-prune status
```

## Troubleshooting

### Docker daemon not running
Make sure Docker is running: `docker ps`

### Permission denied
The script needs Docker access. Add your user to the docker group:
```bash
sudo usermod -aG docker $USER
newgrp docker
```

### Cron job not running
Check the schedule log: `cat ~/.docker-prune-scheduler/schedule.log`

## License

MIT

## Contributing

Issues and PRs welcome!
