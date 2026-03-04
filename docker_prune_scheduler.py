#!/usr/bin/env python3
"""
Docker Prune Scheduler - Automated Docker resource cleanup daemon.
Schedules and executes Docker resource cleanup with retention policies.
"""

import os
import sys
import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from crontab import CronTab
import docker


CONFIG_PATH = os.path.expanduser("~/.docker-prune-scheduler/config.json")
SCHEDULE_MARKER = "# Docker Prune Scheduler"


class DockerPruneScheduler:
    """Main scheduler class for Docker resource cleanup."""

    def __init__(self):
        self.client = docker.from_env()
        self.config_dir = os.path.dirname(CONFIG_PATH)
        self._ensure_config_dir()

    def _ensure_config_dir(self):
        """Ensure config directory exists."""
        os.makedirs(self.config_dir, exist_ok=True)

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        default_config = {
            "schedule": "0 2 * * *",  # Daily at 2 AM
            "retention": {
                "images": {"min_age": "7d", "dangling": True},
                "containers": {"min_age": "24h", "stopped": True},
                "volumes": {"min_age": "7d", "unused": True},
                "networks": {"unused": True}
            },
            "dry_run": False,
            "enabled": True
        }

        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, 'r') as f:
                config = json.load(f)
                # Merge with defaults
                for key, value in default_config.items():
                    if key not in config:
                        config[key] = value
                return config
        return default_config

    def _save_config(self, config: Dict[str, Any]):
        """Save configuration to file."""
        with open(CONFIG_PATH, 'w') as f:
            json.dump(config, f, indent=2)

    def schedule(self, cron_expr: str) -> str:
        """Schedule the prune job using cron."""
        config = self._load_config()
        config["schedule"] = cron_expr
        self._save_config(config)

        # Install cron job
        user_cron = CronTab(user=True)
        # Remove existing job
        user_cron.remove_all(comment=SCHEDULE_MARKER)

        # Add new job
        cmd = f"{sys.executable} {os.path.abspath(__file__)} run >> ~/.docker-prune-scheduler/schedule.log 2>&1"
        job = user_cron.new(command=cmd, comment=SCHEDULE_MARKER)
        job.setall(cron_expr)
        user_cron.write()

        return f"✓ Scheduled: {cron_expr}"

    def status(self) -> Dict[str, Any]:
        """Get current schedule and status."""
        config = self._load_config()
        user_cron = CronTab(user=True)

        # Find our cron job
        scheduled_time = None
        for job in user_cron:
            if job.comment == SCHEDULE_MARKER:
                scheduled_time = str(job.slices)
                break

        return {
            "config_file": CONFIG_PATH,
            "schedule": scheduled_time or config["schedule"],
            "enabled": config["enabled"],
            "retention_policies": config["retention"],
            "last_run": self._get_last_run()
        }

    def _get_last_run(self) -> Optional[str]:
        """Get last run timestamp from log."""
        log_path = os.path.join(self.config_dir, "schedule.log")
        if os.path.exists(log_path):
            with open(log_path, 'r') as f:
                lines = f.readlines()
                if lines:
                    return lines[-1].strip()[:50]
        return None

    def config(self, **kwargs) -> Dict[str, Any]:
        """Update configuration."""
        config = self._load_config()

        if "image_retention" in kwargs:
            config["retention"]["images"]["min_age"] = kwargs["image_retention"]
        if "container_retention" in kwargs:
            config["retention"]["containers"]["min_age"] = kwargs["container_retention"]
        if "volume_retention" in kwargs:
            config["retention"]["volumes"]["min_age"] = kwargs["volume_retention"]
        if "dry_run" in kwargs:
            config["dry_run"] = kwargs["dry_run"]
        if "enable" in kwargs:
            config["enabled"] = kwargs["enable"]

        self._save_config(config)
        return config

    def run(self, dry_run: bool = False) -> Dict[str, Any]:
        """Execute the prune operation."""
        config = self._load_config()
        dry_run = dry_run or config.get("dry_run", False)
        retention = config["retention"]

        results = {
            "dry_run": dry_run,
            "timestamp": datetime.now().isoformat(),
            "actions": []
        }

        # Prune images
        if retention["images"]["dangling"]:
            img_result = self._prune_images(dry_run, retention["images"].get("min_age"))
            results["actions"].append(img_result)

        # Prune containers
        if retention["containers"]["stopped"]:
            cont_result = self._prune_containers(dry_run, retention["containers"].get("min_age"))
            results["actions"].append(cont_result)

        # Prune volumes
        if retention["volumes"]["unused"]:
            vol_result = self._prune_volumes(dry_run, retention["volumes"].get("min_age"))
            results["actions"].append(vol_result)

        # Prune networks
        if retention["networks"]["unused"]:
            net_result = self._prune_networks(dry_run)
            results["actions"].append(net_result)

        return results

    def _prune_images(self, dry_run: bool, min_age: Optional[str] = None) -> Dict[str, Any]:
        """Prune Docker images."""
        filters = {}
        if min_age:
            filters["until"] = min_age

        if dry_run:
            # Preview what would be removed
            images = self.client.images.list(filters=filters)
            dangling = self.client.images.list(filters={"dangling": True})
            return {
                "action": "prune_images",
                "dry_run": True,
                "would_remove": len(dangling),
                "details": [f"{img.id[:12]}: {img.tags}" for img in dangling[:5]]
            }

        result = self.client.images.prune(filters=filters)
        return {
            "action": "prune_images",
            "dry_run": False,
            "removed": len(result.get("ImagesDeleted", [])),
            "space_reclaimed": result.get("SpaceReclaimed", 0)
        }

    def _prune_containers(self, dry_run: bool, min_age: Optional[str] = None) -> Dict[str, Any]:
        """Prune Docker containers."""
        filters = {"status": "exited"}
        if min_age:
            filters["until"] = min_age

        if dry_run:
            containers = self.client.containers.list(all=True, filters=filters)
            return {
                "action": "prune_containers",
                "dry_run": True,
                "would_remove": len(containers),
                "details": [f"{c.id[:12]}: {c.name}" for c in containers[:5]]
            }

        result = self.client.containers.prune(filters=filters)
        return {
            "action": "prune_containers",
            "dry_run": False,
            "removed": len(result.get("ContainersDeleted", [])),
            "space_reclaimed": result.get("SpaceReclaimed", 0)
        }

    def _prune_volumes(self, dry_run: bool, min_age: Optional[str] = None) -> Dict[str, Any]:
        """Prune Docker volumes."""
        filters = {}
        if min_age:
            filters["label"] = f"com.docker.compose.project={min_age}"

        if dry_run:
            volumes = self.client.volumes.list()
            unused = [v for v in volumes if not v.attrs.get("UsageData", {}).get("RefCount", 0)]
            return {
                "action": "prune_volumes",
                "dry_run": True,
                "would_remove": len(unused),
                "details": [f"{v.name}" for v in unused[:5]]
            }

        result = self.client.volumes.prune(filters=filters)
        return {
            "action": "prune_volumes",
            "dry_run": False,
            "removed": len(result.get("VolumesDeleted", [])),
            "space_reclaimed": result.get("SpaceReclaimed", 0)
        }

    def _prune_networks(self, dry_run: bool) -> Dict[str, Any]:
        """Prune Docker networks."""
        if dry_run:
            networks = self.client.networks.list()
            return {
                "action": "prune_networks",
                "dry_run": True,
                "would_remove": len(networks),
                "details": [f"{n.name}" for n in networks[:5]]
            }

        result = self.client.networks.prune()
        return {
            "action": "prune_networks",
            "dry_run": False,
            "removed": len(result.get("NetworksDeleted", []))
        }


def main():
    parser = argparse.ArgumentParser(
        description="Docker Prune Scheduler - Automated Docker resource cleanup"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Schedule command
    schedule_parser = subparsers.add_parser("schedule", help="Schedule cleanup")
    schedule_parser.add_argument("cron", help="Cron expression (e.g., '0 2 * * *')")

    # Run command
    run_parser = subparsers.add_parser("run", help="Execute cleanup")
    run_parser.add_argument("--dry-run", action="store_true", help="Preview without removing")

    # Status command
    subparsers.add_parser("status", help="Show schedule and status")

    # Config command
    config_parser = subparsers.add_parser("config", help="Set retention policies")
    config_parser.add_argument("--images", help="Image retention (e.g., 7d)")
    config_parser.add_argument("--containers", help="Container retention (e.g., 24h)")
    config_parser.add_argument("--volumes", help="Volume retention (e.g., 7d)")
    config_parser.add_argument("--dry-run", action="store_true", help="Enable dry-run mode")
    config_parser.add_argument("--enable", action="store_true", help="Enable scheduling")
    config_parser.add_argument("--disable", action="store_true", help="Disable scheduling")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    scheduler = DockerPruneScheduler()

    try:
        if args.command == "schedule":
            result = scheduler.schedule(args.cron)
            print(result)

        elif args.command == "run":
            result = scheduler.run(dry_run=args.dry_run)
            print(json.dumps(result, indent=2))

        elif args.command == "status":
            result = scheduler.status()
            print(json.dumps(result, indent=2))

        elif args.command == "config":
            kwargs = {}
            if args.images:
                kwargs["image_retention"] = args.images
            if args.containers:
                kwargs["container_retention"] = args.containers
            if args.volumes:
                kwargs["volume_retention"] = args.volumes
            if args.dry_run:
                kwargs["dry_run"] = True
            if args.enable:
                kwargs["enable"] = True
            if args.disable:
                kwargs["enable"] = False

            result = scheduler.config(**kwargs)
            print("Configuration updated:")
            print(json.dumps(result, indent=2))

    except docker.errors.DockerException as e:
        print(f"❌ Docker error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
