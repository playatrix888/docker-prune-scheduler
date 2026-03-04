# Docker Prune Scheduler - Example Usage

## Quick Start

```bash
# Install dependencies
pip install docker python-crontab

# Make executable
chmod +x docker_prune_scheduler.py

# Or use install script
./install.sh
```

## Command Examples

### 1. Check Status (No Docker required)
```bash
python3 docker_prune_scheduler.py status
```

Output:
```json
{
  "config_file": "/home/user/.docker-prune-scheduler/config.json",
  "schedule": "0 2 * * *",
  "enabled": true,
  "retention_policies": {
    "images": {"min_age": "7d", "dangling": true},
    "containers": {"min_age": "24h", "stopped": true},
    "volumes": {"min_age": "7d", "unused": true},
    "networks": {"unused": true}
  },
  "last_run": null
}
```

### 2. Preview Cleanup (Safe - No deletion)
```bash
python3 docker_prune_scheduler.py run --dry-run
```

Output:
```json
{
  "dry_run": true,
  "timestamp": "2026-03-04T13:07:00",
  "actions": [
    {
      "action": "prune_images",
      "dry_run": true,
      "would_remove": 3,
      "details": ["sha256:abc123: <none>", "sha256:def456: <none>"]
    },
    {
      "action": "prune_containers",
      "dry_run": true,
      "would_remove": 2,
      "details": ["abc123def456: nostalgic_wilson", "789012ghi345: determined_buck"]
    },
    {
      "action": "prune_volumes",
      "dry_run": true,
      "would_remove": 1,
      "details": ["my_volume"]
    },
    {
      "action": "prune_networks",
      "dry_run": true,
      "would_remove": 0,
      "details": []
    }
  ]
}
```

### 3. Schedule Daily Cleanup
```bash
python3 docker_prune_scheduler.py schedule "0 2 * * *"
```

Output:
```
✓ Scheduled: 0 2 * * *
```

### 4. Configure Retention Policies
```bash
# Keep images for 3 days only
python3 docker_prune_scheduler.py config --images 3d

# Keep containers for 12 hours
python3 docker_prune_scheduler.py config --containers 12h

# Keep volumes for 30 days
python3 docker_prune_scheduler.py config --volumes 30d
```

### 5. Run Cleanup Manually
```bash
# Preview first
python3 docker_prune_scheduler.py run --dry-run

# Actually run (with confirmation)
python3 docker_prune_scheduler.py run
```

Output:
```json
{
  "dry_run": false,
  "timestamp": "2026-03-04T13:07:00",
  "actions": [
    {
      "action": "prune_images",
      "dry_run": false,
      "removed": 3,
      "space_reclaimed": 1048576
    },
    {
      "action": "prune_containers",
      "dry_run": false,
      "removed": 2,
      "space_reclaimed": 0
    },
    {
      "action": "prune_volumes",
      "dry_run": false,
      "removed": 1,
      "space_reclaimed": 524288
    },
    {
      "action": "prune_networks",
      "dry_run": false,
      "removed": 0
    }
  ]
}
```

### 6. View All Commands
```bash
python3 docker_prune_scheduler.py --help
```

## Common Cron Schedules

- `0 2 * * *` - Daily at 2 AM
- `0 0 * * 0` - Every Sunday at midnight
- `0 */6 * * *` - Every 6 hours
- `0 0 * * 1` - Every Monday at midnight
- `0 3,15 * * *` - Daily at 3 AM and 3 PM

## As a CLI Tool

After running `./install.sh`:

```bash
# Use the short command
docker-prune status
docker-prune run --dry-run
docker-prune schedule "0 2 * * *"
```

## Testing Without Docker

The `status` and `config` commands work even without Docker running:

```bash
# Works without Docker
python3 docker_prune_scheduler.py status
python3 docker_prune_scheduler.py config --images 3d

# Requires Docker
python3 docker_prune_scheduler.py run --dry-run
python3 docker_prune_scheduler.py run
```
