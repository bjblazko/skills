# Inventory and vulnerability commands

Load the sections for what the project or host really contains. Everything
here is read-only unless marked **changes**. Use the project's own tools and
lock files; tools that are missing: ask before installing.

## Find what there is

```sh
git ls-files | grep -E '(^|/)(go\.mod|package(-lock)?\.json|pnpm-lock\.yaml|yarn\.lock|pom\.xml|.*\.gradle(\.kts)?|libs\.versions\.toml|Cargo\.toml|pyproject\.toml|requirements.*\.txt|uv\.lock|Gemfile|composer\.json|.*\.csproj|Package\.swift|conanfile.*|vcpkg\.json|flake\.(nix|lock)|(Docker|Container)file.*|(docker-)?compose.*\.ya?ml|\.nvmrc|\.tool-versions)$'
git ls-files | grep -iE '(^|/)(vendor|third_party|lib|static)/' | head -50   # vendored files
git ls-files .github/workflows .forgejo/workflows .gitlab-ci.yml              # CI actions and images
```

Vendored files: the version is in a `VERSION` file, the header comment or the
script that fetched them. Compare with the registry by hand; no audit sees them.

### Inside a vendored bundle

Find the bundled libraries and their **bundled** versions, then look up each
one like any other package:

```sh
grep -rhoE '(@license|@version|/\*!)[^*]{0,120}' <vendor-dir> | sort -u | head -40              # license banners
grep -rhoE '.{0,60}(version|VERSION)[ ]?[:=][ ]?"[0-9]+\.[0-9]+\.[0-9]+".{0,20}' <vendor-dir> | sort -u | head -40
```

Minified code may keep neither. Then use the lock file of the bundle's own
repository at the released tag. Not evidence: a license list in the project, or
what the registry resolves today; both can name versions other than the bundled
ones. Libraries whose version cannot be found go under "not checked".

## Per ecosystem

| Ecosystem | Behind | Vulnerable | Update (**changes**) |
|---|---|---|---|
| Go | `go list -m -u -f '{{if and .Update (not .Indirect)}}{{.Path}} {{.Version}} -> {{.Update.Version}} ({{.Update.Time}}){{end}}' all` | `govulncheck ./...`; shipped: `govulncheck -mode=binary <file>`, `go version -m <file>` | `go get <mod>@<version> && go mod tidy` |
| npm | `npm outdated` | `npm audit` | `npm install <pkg>@<version>` |
| pnpm / yarn | `pnpm outdated` / `yarn outdated` (Berry: `yarn upgrade-interactive`) | `pnpm audit` / `yarn npm audit` | `pnpm update <pkg>` / `yarn up <pkg>` |
| Maven | `mvn versions:display-dependency-updates versions:display-plugin-updates` | `osv-scanner`, OWASP dependency-check | edit the POM |
| Gradle | `./gradlew dependencyUpdates` (needs the versions plugin) | as Maven | edit the version catalog |
| Python | `uv pip list --outdated`, `pip list --outdated` | `pip-audit` | `uv lock --upgrade-package <pkg>` |
| Rust | `cargo update --dry-run`, `cargo outdated` | `cargo audit` | `cargo update -p <crate>` |
| .NET | `dotnet list package --outdated` | `dotnet list package --vulnerable --include-transitive` | `dotnet add package <pkg> -v <version>` |
| Ruby / PHP | `bundle outdated` / `composer outdated` | `bundle-audit` / `composer audit` | `bundle update <gem>` / `composer update <pkg>` |
| C, C++ | versions in the build files, submodules (`git submodule status`), the package manager | search the advisory by name and version | per project |
| Anything with a lock file | — | `osv-scanner scan source -r .` | — |

Age of a release (settling time): `npm view <pkg> time --json`,
`gh release view <tag> -R <owner/repo> --json publishedAt`.

## Containers and Nix

```sh
podman ps --format '{{.Names}}\t{{.Image}}\t{{.ImageID}}'        # running; same with docker
podman image inspect <image> --format '{{.Digest}} {{.Created}}'
skopeo list-tags docker://<registry>/<image>                      # available tags
trivy image <image>                                               # or: grype <image>
nix flake metadata                                                # inputs and their dates
jq -r '.nodes|to_entries[]|select(.value.locked.lastModified)|[.key,(.value.locked.lastModified|todate)]|@tsv' flake.lock
```

- A base image without a new tag may still have been rebuilt with fixes: compare digests.
- **changes**: `nix flake update <input>` for one input. A new Go/npm dependency set also needs the package's `vendorHash`/`npmDepsHash`; which toolchain a flake ships: `nix eval --raw .#<package>.go.version` where the package exposes it, otherwise from the locked nixpkgs.

## Hosts

| System | Behind | Reboot or restart needed |
|---|---|---|
| Debian, Ubuntu | `apt list --upgradable` (after `apt update`, **changes** the index) | `/var/run/reboot-required`, `needrestart -r l` |
| Fedora, RHEL | `dnf check-update`, `dnf updateinfo list --security` | `dnf needs-restarting -r` |
| Arch | `checkupdates`, `arch-audit` | running kernel (`uname -r`) differs from the installed one |
| Alpine | `apk version -l '<'` | as Arch |
| NixOS | age of the nixpkgs input, `nixos-version`, `vulnix --system` | `readlink /run/booted-system/kernel` differs from `/run/current-system/kernel` |
| macOS | `softwareupdate -l`, `brew outdated` | named by `softwareupdate` |
| Firmware | `fwupdmgr get-updates`; Raspberry Pi: `rpi-eeprom-update` | usually |

State before and after: `systemctl --failed`, `journalctl -p err --since <time>`,
`df -h`, `ss -tlnp` (what listens, and on which address).

## Looking up a vulnerability

```sh
# Known CVEs for one package version; an empty answer means none known.
# Ecosystem names: Go, npm, Maven, PyPI, crates.io, NuGet, RubyGems, Packagist
curl -sSf https://api.osv.dev/v1/query -d '{"package":{"name":"<name>","ecosystem":"npm"},"version":"<version>"}' \
  | jq -r '.vulns[]? | [.id, ((.aliases // [])|join(",")), (.summary // "")] | @tsv'

# Exploited in the wild?
curl -sSfL https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json \
  | jq --arg c "<CVE>" '.vulnerabilities[] | select(.cveID==$c)'

# Probability of exploitation in the next 30 days (0–1)
curl -sSf 'https://api.first.org/data/v1/epss?cve=<CVE>' | jq .data

# Supported versions and end of life
curl -sSfL https://endoflife.date/api/<product>.json | jq '.[0:4]'

# Advisories of a project on GitHub
gh api repos/<owner>/<repo>/security-advisories --jq '.[] | [.ghsa_id,.cve_id,.severity,.published_at,.summary] | @tsv'
```

A failed or blocked request is "not checked", never "no vulnerabilities".
Without network or scanner: the project's release notes and advisory page, and
say that the check was limited.
