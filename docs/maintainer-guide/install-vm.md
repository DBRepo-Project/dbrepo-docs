# Run DBRepo in a virtual machine

The old preconfigured image for DBRepo 1.12 is no longer available.
For DBRepo @DBREPO_VERSION@, create a Linux virtual machine and install Docker Engine
with the Compose plugin. Allocate at least eight virtual CPUs and leave at least
10 GB of RAM available for DBRepo.

Follow the [Docker Compose installation](install-docker.md) inside the guest.
Open `http://localhost` in the guest browser for a local trial. To use another
hostname, configure `BASE_URL` before starting the services. Review the
[deployment configuration](configuration.md) before exposing the VM to other users.
