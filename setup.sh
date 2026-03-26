#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_VERSION="$(tr -d '[:space:]' < "${PROJECT_ROOT}/.python-version")"
APT_PACKAGES=(
  build-essential
  ca-certificates
  curl
  git
  libbz2-dev
  libffi-dev
  libgdbm-dev
  liblzma-dev
  libncurses5-dev
  libncursesw5-dev
  libnss3-dev
  libreadline-dev
  libsqlite3-dev
  libssl-dev
  libxml2-dev
  libxmlsec1-dev
  llvm
  make
  pkg-config
  tk-dev
  wget
  xz-utils
  zlib1g-dev
)

step() {
  printf '\n[%s] %s\n' "setup" "$1"
}

warn() {
  printf '[warning] %s\n' "$1"
}

die() {
  printf '[error] %s\n' "$1" >&2
  exit 1
}

have() {
  command -v "$1" >/dev/null 2>&1
}

require_file() {
  local path="$1"
  [[ -f "$path" ]] || die "Expected file not found: $path"
}

check_os() {
  require_file /etc/os-release
  # shellcheck disable=SC1091
  source /etc/os-release

  local distro_id="${ID:-}"
  local distro_like="${ID_LIKE:-}"
  local distro_summary="${PRETTY_NAME:-unknown Linux distro}"

  case "$distro_id:$distro_like" in
    ubuntu:*|*:ubuntu*|debian:*|*:debian*)
      step "Detected supported distro: ${distro_summary}"
      ;;
    *)
      die "This script supports Ubuntu-based Linux only. Detected: ${distro_summary}"
      ;;
  esac
}

ensure_sudo() {
  have sudo || die "sudo is required. Install sudo or run this on a machine where you have sudo access."
  step "Checking sudo access"
  sudo -v
}

install_system_packages() {
  step "Installing Ubuntu packages required for pyenv and Python builds"
  sudo apt-get update
  sudo apt-get install -y "${APT_PACKAGES[@]}"
}

setup_pyenv_env() {
  export PYENV_ROOT="${PYENV_ROOT:-$HOME/.pyenv}"
  export PATH="${PYENV_ROOT}/bin:$HOME/.local/bin:$PATH"

  have pyenv || die "pyenv was expected on PATH but was not found."
  eval "$(pyenv init -)"
}

install_pyenv_if_needed() {
  if have pyenv; then
    step "pyenv already installed: $(pyenv --version)"
    setup_pyenv_env
    return
  fi

  step "Installing pyenv with curl"
  curl -fsSL https://pyenv.run | bash
  setup_pyenv_env
  step "pyenv installed: $(pyenv --version)"
}

install_python_with_pyenv() {
  if pyenv versions --bare | grep -Fxq "${PYTHON_VERSION}"; then
    step "Python ${PYTHON_VERSION} already installed in pyenv"
    pyenv shell "${PYTHON_VERSION}"
    pyenv local "${PYTHON_VERSION}"
    step "Using Python interpreter: $(pyenv which python)"
    return
  fi

  step "Installing Python ${PYTHON_VERSION} with pyenv if needed"
  if ! pyenv install -s "${PYTHON_VERSION}"; then
    warn "pyenv could not build Python ${PYTHON_VERSION} on the first attempt."
    warn "Installing Ubuntu build packages, then retrying once."
    ensure_sudo
    install_system_packages
    pyenv install -s "${PYTHON_VERSION}"
  fi

  pyenv shell "${PYTHON_VERSION}"
  pyenv local "${PYTHON_VERSION}"
  step "Using Python interpreter: $(pyenv which python)"
}

install_uv_if_needed() {
  if have uv; then
    step "uv already installed: $(uv --version)"
    return
  fi

  step "Installing uv with curl"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
  have uv || die "uv installation completed but uv is still not on PATH. Add \$HOME/.local/bin to PATH and re-run ./setup.sh."
  step "uv installed: $(uv --version)"
}

sync_environment() {
  local python_bin
  python_bin="$(pyenv which python)"

  if [[ -d "${PROJECT_ROOT}/.venv" ]]; then
    step "Reusing existing project virtual environment at ${PROJECT_ROOT}/.venv"
  else
    step "Creating the project virtual environment with uv"
    uv venv --python "${python_bin}" "${PROJECT_ROOT}/.venv"
  fi

  step "Installing project dependencies into .venv"
  uv sync --project "${PROJECT_ROOT}" --python "${PROJECT_ROOT}/.venv/bin/python" --group dev --group notebooks
}

verify_environment() {
  local python_bin="${PROJECT_ROOT}/.venv/bin/python"
  local pytest_bin="${PROJECT_ROOT}/.venv/bin/pytest"

  [[ -x "${python_bin}" ]] || die "Expected virtualenv Python at ${python_bin}"
  [[ -x "${pytest_bin}" ]] || die "Expected pytest at ${pytest_bin}"

  step "Verifying Python version inside .venv"
  "${python_bin}" --version

  step "Verifying package imports and CUDA visibility"
  "${python_bin}" - <<'PY'
import sys
import attention_lab
import einops
import torch

print(f"Python: {sys.version.split()[0]}")
print(f"attention_lab: {attention_lab.__file__}")
print(f"torch: {torch.__version__}")
print(f"einops: {einops.__version__}")
print(f"torch.cuda.is_available(): {torch.cuda.is_available()}")
print(f"torch.cuda.device_count(): {torch.cuda.device_count()}")
PY

  if have nvidia-smi; then
    step "Running nvidia-smi for direct GPU visibility"
    if ! nvidia-smi; then
      warn "nvidia-smi failed. Python setup is complete, but the host NVIDIA driver stack appears unhealthy."
    fi
  else
    warn "nvidia-smi is not installed. Skipping direct GPU visibility check."
  fi

  step "Running pytest smoke tests"
  uv run --project "${PROJECT_ROOT}" --python "${python_bin}" --no-sync pytest
}

print_next_steps() {
  cat <<EOF

[setup] Completed.

Next steps:
  1. Activate the environment:
     source .venv/bin/activate
  2. Run tests:
     uv run --no-sync pytest
  3. Start building inside core/attention

If you open a new shell later and pyenv is not found, add these lines temporarily:
  export PYENV_ROOT="\$HOME/.pyenv"
  export PATH="\$PYENV_ROOT/bin:\$HOME/.local/bin:\$PATH"
  eval "\$(pyenv init -)"
EOF
}

main() {
  cd "${PROJECT_ROOT}"

  step "Starting setup in ${PROJECT_ROOT}"
  check_os
  install_pyenv_if_needed
  install_python_with_pyenv
  install_uv_if_needed
  sync_environment
  verify_environment
  print_next_steps
}

main "$@"
