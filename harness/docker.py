import os
import subprocess
from contextlib import contextmanager
from uuid import uuid4

from minisweagent.environments.docker import DockerEnvironment

IMAGE = "docker.io/library/python@sha256:b6c8b3cdda79aab46623f5a2c4a2262cc0f01d430dd5aab7f704c6f39d4bb1ba"
PLATFORM = "linux/amd64"
MIRROR = "public.ecr.aws/docker/library/python@" + IMAGE.split("@", 1)[1]


class Container(DockerEnvironment):
    def _start_container(self):
        self.container_id = f"verify-harness-{uuid4().hex}"
        subprocess.run(
            ["docker", "run", "-d", "--name", self.container_id,
             "--platform", PLATFORM, "--network", "none", "--cap-drop", "ALL",
             "--security-opt", "no-new-privileges", "--memory", "512m",
             "--pids-limit", "128", "--workdir", "/workspace", self.config.image,
             "sleep", "30m"],
            check=True, capture_output=True, timeout=120,
        )

    def cleanup(self):
        # The context manager owns cleanup, including when Docker startup fails.
        pass

    def command(self, *args, data=None, check=True, timeout=30):
        return subprocess.run(
            ["docker", "exec", "-i", self.container_id, *args],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=check, timeout=timeout,
        )


@contextmanager
def workspace(snapshot, image=IMAGE):
    container = Container.__new__(Container)
    try:
        launch_image = MIRROR if image == IMAGE and os.getenv("VERIFY_HARNESS_IMAGE_MIRROR") == "1" else image
        container.__init__(image=launch_image, cwd="/workspace", executable="docker")
        container.command("tar", "-xf", "-", data=snapshot)
        yield container
    finally:
        if container.container_id:
            subprocess.run(
                ["docker", "rm", "-f", container.container_id],
                capture_output=True, timeout=15,
            )
