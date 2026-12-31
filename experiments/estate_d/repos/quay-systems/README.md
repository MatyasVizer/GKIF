# Quay systems

Programs for the cabins at the terminals. They are written in Rust, because the computers there are old and nobody wants to climb up to restart them. Ansible installs them as systemd units:

```sh
ansible-playbook -i ansible/inventory/stage.ini ansible/site.yml
```

The values for each program are in `ansible/group_vars/`, one folder per environment. A cabin holds at most one instance of a program.

* [checkin-api](checkin-api/README.md)
* [lane-allocator](lane-allocator/README.md)
* [weighbridge-reader](weighbridge-reader/README.md)
