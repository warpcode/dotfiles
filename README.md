# Dotfiles

This is a personal collection of dotfiles for *nix systems, designed to create a consistent and powerful command-line experience across multiple machines. It uses `chezmoi` for managing configurations, templates, and external dependencies, and `mise` for managing system packages, runtimes, and tools.

## Requirements

The bootstrap script handles most requirements automatically. On a fresh system, you only need:

- **curl** - To download and run the bootstrap script.
- **sudo** access - To configure repositories and run initial system installs.

The following will be bootstrapped automatically:
- **chezmoi** - Dotfiles and state manager.
- **mise** - Polyglot tool manager.

## Features

This dotfiles repository comes with a wide range of features to enhance your shell environment:

-   **Modular Zsh Configuration:** The Zsh configuration is organized into `config`, `functions`, `apps`, and `projects` directories, making it easy to extend and manage.
-   **Cross-Platform Support:** An installation script is provided to install dependencies on macOS, Debian/Ubuntu, Fedora, Arch Linux, and Termux.
-   **Oh My Zsh Integration:** Includes the popular [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh) framework for themes and plugins.
-   **AI Command-Line Tools:** A suite of aliases and functions for interacting with AI providers and tooling directly from the command line, including:
    -   `ai.chat <provider>/<model> [prompt]`: Chat against any configured OpenAI-compatible provider (openai, openrouter, groq, docker, ollama, opencode, …).
    -   `ai.models`, `ai.models.free`: List models from a provider, including a free-model filter.
    -   `ai.provider.list`, `ai.provider.define`: Manage the provider registry.
    -   `ai.speckit`, `ai.speckit.init`: Run the [spec-kit](https://github.com/github/spec-kit) CLI via `uvx`.
    -   Providers are defined in [`dot_zsh/apps/ai/providers/`](dot_zsh/apps/ai/providers/) (openai, openrouter, groq, docker, ollama, opencode).
-   **Python Virtualenv Helpers:** Provides helper functions (`python.vrun`, `python.load-venv`) to activate and manage Python virtual environments (`.venv`).
-   **Project-Specific Workflows:** The [`dot_zsh/projects/`](dot_zsh/projects/) directory allows you to define aliases and functions to streamline workflows for your individual projects.
-   **FZF Integration:** Integrates [fzf](https://github.com/junegunn/fzf) for powerful fuzzy history search.
-   **Neovim:** Configurable via [`dot_zsh/projects/neovim.zsh`](dot_zsh/projects/neovim.zsh), which provides `nvim.cd` / `nvim.edit` helpers to clone and edit the [warpcode/vim-config](https://github.com/warpcode/vim-config) repository inside a tmux session.
-   **Automatic PATH management:** Automatically scans `/opt/` and `~/.local/opt/` for subdirectories containing `bin`, `sbin`, `usr/bin`, `usr/sbin`, `usr/local/bin`, and `usr/local/sbin`, and adds them to PATH.
-   **KeePassXC Integration:** The [`df.keepass`](dot_local/bin/executable_df.keepass) helper wraps `keepassxc-cli` for vault access.
-   **GitHub Release Installer:** Automatically downloads and installs applications directly from GitHub releases. Supports OS and architecture detection, version management, and creates executable symlinks in a `bin/` directory. Configurable installation directory via `GITHUB_RELEASES_INSTALL_DIR` environment variable (defaults to `~/.local/opt`).

## Installation

The recommended way to install these dotfiles is via the bootstrap script:

```bash
# Using curl
curl -fsSL https://raw.githubusercontent.com/warpcode/dotfiles/master/install.sh | bash

# Using wget
wget -O- https://raw.githubusercontent.com/warpcode/dotfiles/master/install.sh | bash
```

This script will:
1. Detect your OS and install core dependencies (`git`, `zsh`, `curl`, `jq`).
2. Clone this repository to `${DOTFILES_INSTALL_DIR:-~/.dotfiles}` (overridable).
3. Install `chezmoi` and `mise` if missing.
4. Run `mise bootstrap --only packages -y` for system packages.
5. Apply the dotfiles via `chezmoi init --apply` (runs `run_once_after_*` and `run_after_*` scripts, including setting `zsh` as the default shell, refreshing Linux fonts, running post-apply hooks, and securing SSH key permissions).
6. Run `mise install` to install versioned CLI tools, language runtimes, LSPs, and AI tooling.

Optional flags accepted by `install.sh`: `--profile <default|work|phone>`, `--git-name <name>`, `--git-email <email>`, and `--keepass-db <path>`.

### Manual Installation (Optional)

If you prefer to install manually:

1.  Clone the repository:
    ```bash
    git clone https://github.com/warpcode/dotfiles.git ~/.dotfiles
    cd ~/.dotfiles
    ```

2.  Run the installer:
    ```bash
    ./install.sh
    ```

### Installing Applications from GitHub Releases

Helper functions in [`dot_zsh/functions/github.zsh`](dot_zsh/functions/github.zsh) fetch and install GitHub release artifacts:

- `github.get_latest_release <owner>/<repo>` — returns the latest tag.
- `github.get_asset_url <owner>/<repo> <version> [pattern...]` — resolves release asset URLs for `<version>`, filtered by optional `[pattern...]` globs.
- `github.install_release <app> <owner>/<repo> <version>` — auto-detects OS/architecture, downloads matching asset, extracts `.tar.gz`/`.zip`/`.tgz`, flattens a single nested `bin/` or `lib/` wrapper dir, and symlinks top-level executables into `bin/` when `bin/` is absent or empty.

Extraction lands in `$GITHUB_RELEASES_INSTALL_DIR/<app>` (default base `~/.local/opt`). Set the variable to override.

## External Dependencies

This repository has no git submodules. Tool configurations live in-tree (e.g. [`dot_zsh/config/50-oh-my-zsh.zsh`](dot_zsh/config/50-oh-my-zsh.zsh) loads Oh My Zsh from `~/.local/opt/ohmyzsh`), while external repositories and archives are managed declaratively via Chezmoi externals under [`.chezmoiexternals/`](.chezmoiexternals/):

- [`.chezmoiexternals/zsh.toml`](.chezmoiexternals/zsh.toml) — Oh My Zsh (`~/.local/opt/ohmyzsh`) and `zsh-autosuggestions` (`~/.oh-my-zsh/custom/plugins/zsh-autosuggestions`).
- [`.chezmoiexternals/fonts.toml.tmpl`](.chezmoiexternals/fonts.toml.tmpl) — DejaVuSansMono Nerd Font (non-Termux).
- [`.chezmoiexternals/antigravity.toml.tmpl`](.chezmoiexternals/antigravity.toml.tmpl) — Antigravity Hub archive (Linux `default` profile).

To apply repository updates after pulling, or force an immediate refresh of externals before their `refreshPeriod` expires:

```bash
chezmoi apply
chezmoi apply --refresh-externals
```

## Troubleshooting

### Dependencies not installing?
- Ensure your OS is supported (macOS, Debian/Ubuntu, Fedora, Arch Linux, Termux)
- Check that you have `sudo` access for system package installation
- For GitHub releases, ensure `curl`, `jq`, and `tar` are available

### Conflicts with existing configuration?
- The dotfiles use `chezmoi` to manage configuration files. If there is a conflict in your home directory, `chezmoi diff` or `chezmoi apply` will prompt you to merge or overwrite changes.
- Check for conflicts in `~/.zshrc`, `~/.gitconfig`, etc.
- Machine-local overrides can be added to `~/.zshrc.local` (sourced at the end of [`dot_zshrc.tmpl`](dot_zshrc.tmpl)).

### Profiles
- Different configurations and packages are conditionally loaded based on profiles (`default`, `work`, `phone`).
- During `chezmoi init` (or `./install.sh --profile <name>`), the selected profile is saved in Chezmoi's data (`.chezmoi.toml.tmpl`) and exported as `DOTFILES_PROFILE` in `~/.zshrc` (from [`dot_zshrc.tmpl`](dot_zshrc.tmpl)), which also drives `MISE_ENV` and Chezmoi profile filtering. `~/.dotfiles_profile` (managed via `df.fs profile set <name>`) is used as a fallback by `dot_zsh/init.zsh` and `df.fs` when `DOTFILES_PROFILE` is unset.

### Customizing the setup
- Add personal aliases/functions to `~/.zshrc.local` (sourced after the main config).
- Add project-specific settings as new files under `dot_zsh/projects/`.
- Modify `GITHUB_RELEASES_INSTALL_DIR` to change where GitHub releases are installed.

## Customization

### Adding new applications
Create a new file in [`dot_zsh/apps/yourapp.zsh`](dot_zsh/apps/):
```zsh
# Add app-specific configuration
alias youralias="yourapp --option"
```

### Project-specific configurations
Add files to [`dot_zsh/projects/yourproject.zsh`](dot_zsh/projects/) for project-specific aliases and functions.

### Overriding settings
Add machine-local aliases or environment overrides to `~/.zshrc.local`. It is sourced at the end of [`dot_zshrc.tmpl`](dot_zshrc.tmpl), after the main configuration.

