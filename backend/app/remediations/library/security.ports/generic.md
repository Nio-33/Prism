---
check_id: security.ports
stack: generic
severity: high
last_reviewed: 2026-05-08
---

## What's broken

A TCP port that should not be exposed to the public internet (database, FTP, Telnet) is reachable from outside your network.

## Why it matters

A publicly reachable database port is a full game-over: an attacker can connect directly to your data store, often with default or weak credentials, and read or modify everything. Even with strong credentials, exposed services are a high-value target for credential-stuffing and CVE-exploitation.

The specific ports Prism probes:

| Port  | Service       | If open      |
|-------|---------------|--------------|
| 21    | FTP           | high — plaintext, deprecated |
| 23    | Telnet        | high — plaintext, deprecated |
| 3306  | MySQL         | critical |
| 5432  | PostgreSQL    | critical |
| 6379  | Redis         | critical |
| 9200  | Elasticsearch | critical |
| 27017 | MongoDB       | critical |

## Fix

The port should not be reachable from the public internet. Three layers — pick the appropriate one(s):

### 1. Bind to localhost only

If only your application server (running on the same box) talks to the database, bind the database to `127.0.0.1`:

**Postgres** (`postgresql.conf`):
```
listen_addresses = 'localhost'
```

**MySQL** (`my.cnf`):
```
bind-address = 127.0.0.1
```

**Redis** (`redis.conf`):
```
bind 127.0.0.1 ::1
```

**MongoDB** (`mongod.conf`):
```yaml
net:
  bindIp: 127.0.0.1
```

After changing, restart the service.

### 2. Firewall at the host

If localhost-binding isn't possible (multi-host setup), use the host firewall to allow only your app server's IP:

```bash
# UFW (Ubuntu/Debian)
sudo ufw deny 3306
sudo ufw allow from 10.0.1.10 to any port 3306  # only your app server

# iptables direct
sudo iptables -A INPUT -p tcp --dport 3306 -s 10.0.1.10 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 3306 -j DROP
```

### 3. Cloud security group

On AWS/GCP/Hetzner Cloud, the cleanest layer is the cloud-provider firewall (security group, network policy, Hetzner Cloud Firewall). Restrict the port to only your app server's IPs or VPC CIDR. Public 0.0.0.0/0 ingress on database ports should never exist.

## Verify

From a machine *outside* your network:

```bash
nc -zv your-domain.example 5432
# Should output: connection refused (or timeout)
```

Re-scan in Prism — `security.ports` should return to PASS.

## Also worth doing

If you discovered an exposed database port, assume it's been scanned. Rotate credentials. Audit access logs. Snapshot the data store. Check for unfamiliar accounts/keys.
