import os
import yaml
import getpass
import json
import copy
import base64
import hashlib
import tempfile
try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False
from ..utils.ui import print_success, print_error, print_info, print_header, print_warning, console

# Default configuration
DEFAULT_CONFIG = {
    "defaults": {
        "commit_message": "Update from PyGitUp",
        "branch": "main"
    },
    "github": {
        "username": "",
        "token": "",
        "token_file": "",
        "ai_api_key": "",
        "openai_api_key": "",
        "anthropic_api_key": "",
        "ollama_base_url": "",
        "ai_provider": "gemini",
        "default_description": "Repository created with PyGitUp",
        "default_private": False
    },
    "batch": {
        "max_files": 100,
        "continue_on_error": False
    },
    "performance": {
        "max_parallel_uploads": 5,
        "timeout": 30
    },
    "logging": {
        "enabled": False,
        "file": "pygitup.log",
        "level": "INFO"
    },
    "templates": {
        "directory": "./templates"
    },
    "scheduling": {
        "offline_queue_file": ".pygitup_offline_queue"
    },
    "analytics": {
        "period": "last-month"
    }
}

# Global cache for the session key so we don't ask for password on every single read
_SESSION_KEY = None
_SESSION_KEY_SALT = None


def _register_session_key(key, salt):
    """Cache a key together with the salt it was derived from."""
    global _SESSION_KEY, _SESSION_KEY_SALT
    _SESSION_KEY = key
    _SESSION_KEY_SALT = salt


def derive_key(password, salt):
    """Derives a strong key from a password using PBKDF2."""
    if not HAS_CRYPTO: return None
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))

def get_master_key(salt):
    """Retrieves or prompts for the master session key.

    A cached key is only valid for the salt it was derived from; reusing it for
    a different profile silently decrypts nothing.
    """
    if _SESSION_KEY and _SESSION_KEY_SALT == salt:
        return _SESSION_KEY

    print_warning("🔐 Vault Locked: Master Password required for this session.")
    password = getpass.getpass("🔑 Enter Master Password: ")
    key = derive_key(password, salt)
    _register_session_key(key, salt)
    return key

def encrypt_data(data, salt):
    """Encrypts sensitive data with a password-derived key. Requires cryptography."""
    if not data: return ""
    if HAS_CRYPTO:
        try:
            key = get_master_key(salt)
            f = Fernet(key)
            return f.encrypt(data.encode()).decode()
        except Exception as e:
            print_error(f"Encryption failed: {e}")
            return ""
    else:
        print_error("CRITICAL: 'cryptography' library missing. Cannot encrypt sensitive data.")
        print_info("Install it now: pip install cryptography")
        raise RuntimeError("Insecure storage attempt blocked.")

def decrypt_data(data, salt):
    """Decrypts sensitive data with a password-derived key. Requires cryptography."""
    if not data: return ""
    if not HAS_CRYPTO:
        print_error("CRITICAL: 'cryptography' library missing. Cannot decrypt sensitive data.")
        return ""

    try:
        key = get_master_key(salt)
        f = Fernet(key)
        return f.decrypt(data.encode()).decode().strip()
    except Exception:
        # Don't print error here to avoid noise during background loads,
        # but return empty to signify failure.
        return ""

def _encrypt_with_key(data, key):
    """Encrypt with an explicit Fernet key (no session-global dependency)."""
    if not data:
        return ""
    if not HAS_CRYPTO or not key:
        raise RuntimeError("Encryption requested without a usable key.")
    return Fernet(key).encrypt(data.encode()).decode()


def _decrypt_with_key(data, key):
    """Decrypt with an explicit Fernet key. Returns '' on failure."""
    if not data:
        return ""
    if not HAS_CRYPTO or not key:
        return ""
    try:
        return Fernet(key).decrypt(data.encode()).decode().strip()
    except Exception:
        return ""


def _profile_has_encrypted_values(profile):
    github = (profile or {}).get("github", {})
    return any(
        github.get(field)
        for field in ("token", "ai_api_key", "openai_api_key", "anthropic_api_key")
    )


def _verify_profile_password(profile, key):
    """Verify a candidate key against any encrypted value already in the profile."""
    github = (profile or {}).get("github", {})
    encrypted_fields = [
        github.get("token"),
        github.get("ai_api_key"),
        github.get("openai_api_key"),
        github.get("anthropic_api_key"),
    ]
    encrypted_fields = [value for value in encrypted_fields if value]
    if not encrypted_fields:
        return True
    return all(_decrypt_with_key(value, key) for value in encrypted_fields)


def get_config_dir():
    """Returns the platform-specific hidden directory for PyGitUp config."""
    home = os.path.expanduser("~")
    config_dir = os.path.join(home, ".pygitup_config")
    profiles_dir = os.path.join(config_dir, "profiles")
    if not os.path.exists(profiles_dir):
        os.makedirs(profiles_dir, mode=0o700, exist_ok=True)
    try:
        if os.name != "nt":
            os.chmod(config_dir, 0o700)
            os.chmod(profiles_dir, 0o700)
    except OSError:
        pass
    return config_dir

def _validate_profile_name(profile_name):
    import re
    if not profile_name or len(profile_name) > 64:
        raise ValueError("Invalid profile name.")
    if not re.match(r'^[a-zA-Z0-9_-]+$', profile_name):
        raise ValueError("Security Alert: Invalid profile name. Use alphanumerics, -, _.")
    return True

def validate_config_path(config_path):
    config_dir = os.path.realpath(get_config_dir())
    requested_path = os.path.realpath(os.path.abspath(config_path))
    try:
        if os.path.commonpath([requested_path, config_dir]) != config_dir:
            raise ValueError("Security Alert: Unauthorized configuration path.")
    except ValueError:
        raise ValueError("Security Alert: Unauthorized configuration path.")
    return True

def get_active_profile_path():
    config_dir = get_config_dir()
    settings_path = os.path.join(config_dir, "settings.json")
    active_profile = "default"
    if os.path.exists(settings_path):
        try:
            with open(settings_path, 'r') as f:
                settings = json.load(f)
                active_profile = settings.get("active_profile", "default")
        except (json.JSONDecodeError, IOError):
            # Fallback to default if settings are corrupted or unreadable
            active_profile = "default"
    try:
        _validate_profile_name(active_profile)
    except ValueError:
        active_profile = "default"
    return os.path.join(config_dir, "profiles", f"{active_profile}.yaml")

def set_active_profile(profile_name):
    try:
        _validate_profile_name(profile_name)
    except ValueError as e:
        return False, str(e)
    config_dir = get_config_dir()
    settings_path = os.path.join(config_dir, "settings.json")
    profile_path = os.path.join(config_dir, "profiles", f"{profile_name}.yaml")
    # Ensure resolved path stays inside profiles dir (commonpath check)
    profiles_dir = os.path.realpath(os.path.join(config_dir, "profiles"))
    if os.path.commonpath([os.path.realpath(profile_path), profiles_dir]) != profiles_dir:
        return False, "Security Alert: Unauthorized profile path."
    if not os.path.exists(profile_path):
        return False, f"Profile '{profile_name}' does not exist."
    try:
        with open(settings_path, 'w') as f:
            json.dump({"active_profile": profile_name}, f)
        # Clear session key on switch to force re-auth for new profile
        global _SESSION_KEY, _SESSION_KEY_SALT
        _SESSION_KEY = None
        _SESSION_KEY_SALT = None
        os.environ.pop("PYGITUP_PASSWORD", None)
        return True, f"Switched to profile: {profile_name}"
    except Exception as e: return False, str(e)

def list_profiles():
    profiles_dir = os.path.join(get_config_dir(), "profiles")
    if not os.path.exists(profiles_dir): return []
    return [f.replace(".yaml", "") for f in os.listdir(profiles_dir) if f.endswith(".yaml")]

def load_config(config_path=None, decrypt=True):
    """Load configuration from the active profile.

    Args:
        config_path: Optional explicit profile path.
        decrypt: When False, return the stored ciphertext without prompting for
            the master password. Local-only modes use this to avoid a
            credential gate before they need any secret.
    """
    config = copy.deepcopy(DEFAULT_CONFIG)
    if config_path is None:
        config_path = get_active_profile_path()
    else:
        try: validate_config_path(config_path)
        except ValueError as e:
            print_error(str(e))
            return config

    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                file_config = yaml.safe_load(f)
                if file_config:
                    # Deep merge: copy ALL sections from file_config to config
                    for section in file_config:
                        if section in config and isinstance(config[section], dict) and isinstance(file_config[section], dict):
                            config[section].update(file_config[section])
                        else:
                            # For non-dict sections or new sections, just copy
                            config[section] = file_config[section]

                    # Extract salt and decrypt only when requested. Any
                    # failure must clear secrets; returning ciphertext as a
                    # token would send gAAAA... as an Authorization header.
                    salt_hex = config.get("security", {}).get("salt", "")
                    secret_fields = ("token", "ai_api_key", "openai_api_key", "anthropic_api_key")
                    if salt_hex and decrypt:
                        try:
                            salt = bytes.fromhex(salt_hex)
                        except ValueError:
                            print_warning("Invalid vault salt in profile; encrypted fields cleared.")
                            for field in secret_fields:
                                config["github"][field] = ""
                        else:
                            raw_ollama_url = config["github"].get("ollama_base_url", "")
                            for field in secret_fields:
                                config["github"][field] = decrypt_data(config["github"].get(field), salt)
                            # Stored as plaintext by the wizard: do not lose it
                            # when Fernet rejects it.
                            config["github"]["ollama_base_url"] = (
                                decrypt_data(raw_ollama_url, salt) or raw_ollama_url
                            )
        except Exception as e:
            print_warning(f"Could not load config: {e}")
            for field in ("token", "ai_api_key", "openai_api_key", "anthropic_api_key"):
                config["github"][field] = ""
    return config

def get_github_token(config):
    token = config["github"].get("token")
    if token: return token.strip()
    token = os.environ.get("GITHUB_TOKEN")
    if token: return token.strip()
    return ""

def get_github_username(config):
    user = config["github"].get("username")
    return user.strip() if user else ""

def configuration_wizard(profile_name=None):
    """Guides the user through one-time encrypted setup."""
    print_header("PyGitUp Secure Setup")
    if not HAS_CRYPTO:
        print_error("The 'cryptography' package is required to create a secure profile.")
        print_info("Install it with: pip install cryptography")
        return

    if not profile_name:
        profile_name = input("🏷️ Enter profile name [default]: ") or "default"
    try:
        _validate_profile_name(profile_name)
    except ValueError as e:
        print_error(str(e))
        return

    config_path = os.path.join(get_config_dir(), "profiles", f"{profile_name}.yaml")
    existing_config = {}
    mode = "overwrite"

    if os.path.exists(config_path):
        print_warning(f"Profile '{profile_name}' already exists.")
        console.print("\n[bold]Choose an action:[/bold]")
        console.print("  1: [red]Overwrite[/red] (Reset all credentials)")
        console.print("  2: [green]Fill Missing[/green] (Keep existing, add new ones)")
        console.print("  3: [white]Cancel[/white]")

        choice = input("\n👉 Choice: ").strip()
        if choice == '3':
            return
        if choice == '2':
            mode = "fill_missing"
            try:
                with open(config_path, 'r') as f:
                    existing_config = yaml.safe_load(f) or {}
            except (yaml.YAMLError, IOError) as e:
                print_warning(f"Could not read existing profile: {e}. Starting fresh.")
                existing_config = {}

    console.print(f"\n[cyan]Context: {profile_name}[/cyan] | Mode: {mode}\n")

    # 1. AI Provider Selection
    console.print("\n[bold]Select Default AI Provider:[/bold]")
    console.print("  1: Google Gemini (Professional recommended)")
    console.print("  2: OpenAI (GPT-4)")
    console.print("  3: Anthropic (Claude 3.5)")
    console.print("  4: Ollama (Local/Self-hosted)")

    prov_choice = input("\n👉 Choice [1]: ").strip() or "1"
    providers = {"1": "gemini", "2": "openai", "3": "anthropic", "4": "ollama"}
    ai_provider = providers.get(prov_choice, "gemini")

    # 2. Set Master Password
    password = getpass.getpass("🔐 Set Master Password for this profile: ")
    confirm = getpass.getpass("🔐 Confirm Password: ")
    if password != confirm:
        print_error("Passwords do not match.")
        return
    if mode == "overwrite" and len(password) < 8:
        print_error("Master password must be at least 8 characters.")
        return

    # 3. Establish salt/key. Fill-missing must reuse the existing salt so
    # retained ciphertext remains decryptable, and must verify the password
    # before writing anything.
    global _SESSION_KEY
    existing_salt_hex = (existing_config.get("security") or {}).get("salt", "")
    if mode == "fill_missing" and not existing_salt_hex and _profile_has_encrypted_values(existing_config):
        print_error("Existing profile contains encrypted values but no salt. Refusing to corrupt it.")
        print_info("Choose Overwrite to create a new encrypted profile.")
        return
    if mode == "fill_missing" and existing_salt_hex:
        try:
            salt = bytes.fromhex(existing_salt_hex)
        except ValueError:
            print_error("Existing profile has an invalid salt. Refusing to overwrite it.")
            return
        key = derive_key(password, salt)
        if not _verify_profile_password(existing_config, key):
            print_error("Master password does not match the existing profile. No changes written.")
            return
    else:
        salt = os.urandom(16)
        key = derive_key(password, salt)
    _register_session_key(key, salt)

    config_to_save = copy.deepcopy(DEFAULT_CONFIG)
    config_to_save["github"]["ai_provider"] = ai_provider

    if mode == "fill_missing" and existing_config:
        for section, values in existing_config.items():
            if section == "security":
                continue
            if isinstance(values, dict) and isinstance(config_to_save.get(section), dict):
                config_to_save[section].update(values)
            else:
                config_to_save[section] = values

    # GitHub Username
    u = input("GitHub Username: ").strip()
    if u:
        config_to_save["github"]["username"] = u
    elif mode == "fill_missing":
        config_to_save["github"]["username"] = existing_config.get("github", {}).get("username", "")

    # GitHub Token
    t = getpass.getpass("GitHub Token (Hidden): ").strip()
    if t:
        config_to_save["github"]["token"] = _encrypt_with_key(t, key)
    elif mode == "fill_missing":
        config_to_save["github"]["token"] = existing_config.get("github", {}).get("token", "")
    else:
        config_to_save["github"]["token"] = ""

    # AI Keys based on selection
    if ai_provider == "gemini":
        a = getpass.getpass("Gemini AI Key (Hidden): ").strip()
        if a:
            config_to_save["github"]["ai_api_key"] = _encrypt_with_key(a, key)
    elif ai_provider == "openai":
        a = getpass.getpass("OpenAI API Key (Hidden): ").strip()
        if a:
            config_to_save["github"]["openai_api_key"] = _encrypt_with_key(a, key)
    elif ai_provider == "anthropic":
        a = getpass.getpass("Anthropic API Key (Hidden): ").strip()
        if a:
            config_to_save["github"]["anthropic_api_key"] = _encrypt_with_key(a, key)
    elif ai_provider == "ollama":
        a = input("Ollama Base URL [http://localhost:11434]: ").strip()
        if a:
            config_to_save["github"]["ollama_base_url"] = a

    config_to_save["security"] = {"salt": salt.hex()}
    tmp_path = None
    try:
        os.makedirs(os.path.dirname(config_path), mode=0o700, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=os.path.dirname(config_path), prefix=".profile-", suffix=".tmp"
        )
        with os.fdopen(fd, "w") as f:
            yaml.safe_dump(config_to_save, f, default_flow_style=False)
        if os.name != "nt":
            os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, config_path)
        tmp_path = None
        set_active_profile(profile_name)
        print_success(f"Profile '{profile_name}' encrypted and locked!")
    except Exception as e:
        print_error(f"Error locking profile: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def check_crypto_installed():
    if not HAS_CRYPTO:
        print_warning("CRITICAL SECURITY RISK: 'cryptography' library missing.")
        print_info("Install immediately: pkg install python-cryptography")