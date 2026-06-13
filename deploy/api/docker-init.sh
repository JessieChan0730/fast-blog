#!/bin/sh
set -eu

require_env() {
    name="$1"
    value="$(eval "printf '%s' \"\${$name:-}\"")"
    if [ -z "$value" ]; then
        echo "ERROR: $name is required for automatic initialization." >&2
        exit 2
    fi
}

reject_placeholder() {
    name="$1"
    value="$(eval "printf '%s' \"\${$name:-}\"")"
    case "$value" in
        __REPLACE_ME*|__GENERATE_WITH_*)
            echo "ERROR: replace placeholder value for $name before deployment." >&2
            exit 2
            ;;
    esac
}

require_env ADMIN_PASSWORD
require_env DB_PASSWORD
require_env DB_ROOT_PASSWORD
require_env JWT_SECRET_KEY

reject_placeholder ADMIN_PASSWORD
reject_placeholder DB_PASSWORD
reject_placeholder DB_ROOT_PASSWORD
reject_placeholder JWT_SECRET_KEY

alembic upgrade head
python -m scripts.init
python -m scripts.create_superuser
