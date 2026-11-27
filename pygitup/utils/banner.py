import sys
import time
import os
import random

from .. import __version__

# ANSI color codes
CYAN = "\033[96m"
MAGENTA = "\033[95m"
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
WHITE = "\033[97m"
BOLD = "\033[1m"
RESET = "\033[0m"

# --- THE MEGA COLLECTION (105+ BANNERS: ART + FONTS) ---
BANNERS = [
    # --- ORIGINAL ARTISTIC / GRAPHICAL BANNERS ---
    rf"""{CYAN}{BOLD}
          .       . 
         / \     / \ 
        /   \   /   \ 
       /  P  \ /  Y  \ 
      /_______"\/_______
      |       |       | 
      |   G   |   I   | 
      |       |       | 
      |_______|_______| 
     / \     / \     / \ 
    /   \   /   \   /   \ 
   /  T  \ /  U  \ /  P  \ 
  /_______"\/_______"\/_______
{RESET}""",

    rf"""{GREEN}{BOLD}
 ___________________________
|  _______________________  |
| | P Y G I T U P   v2.0  | |
| |_______________________| |
|  ___ ___ ___   ___ ___  | |
| | 7 | 8 | 9 | | + | - | | |
| |___|___|___| |___|___| | |
| | 4 | 5 | 6 | | x | / | | |
| |___|___|___| |___|___| | |
| | 1 | 2 | 3 | | . | = | | |
| |___|___|___| |___|___| | |
|___________________________|
{RESET}""",

    rf"""{RED}{BOLD}
           ^
          / \
         / _ \
        | / \ |
        || P ||
        || Y ||
        || G ||
        || I ||
        || T ||
        || U ||
        || P ||
       /|_____|\
      /  _|_  \
     /__/   \__\
        ( ! )
        )   (
       (  v  )
{RESET}""",

    rf"""{WHITE}{BOLD}
         .--.
      .-(    ).
     (___ .  ___)
    (   P Y G    )
   (  I T U P   )
    (___.___.____)
{RESET}""",

    rf"""{MAGENTA}{BOLD}
      ,/\,
    ,'/  \`.
  ,' / P  \ `. 
 <  <  Y   >  > 
  `. \ G  / ,' 
    `."/,'
      `\´
{RESET}""",

    rf"""{BLUE}{BOLD}
 ┌─────────┐
 │ P Y G I │o─┐
 └─────────┘  │
    ┌─o───────┘
    │  ┌─────────┐
    └─o│ T U P   │
       └─────────┘
{RESET}""",

    rf"""{YELLOW}{BOLD}
  _______________________
 / \                     \
|   |  P Y G I T U P    |
 \_ |  AUTOMATION KIT   |
    |  _________________| 
    | / 
    |/
{RESET}""",

    rf"""{CYAN}{BOLD}
   / \
  | P |
  |.Y.|
  | G |
 \  I  / 
  \ T / 
   \U/
    V
{RESET}""",

    rf"""{WHITE}{BOLD}
       ^
      / \
     / P \
    /  Y  \
   /   G   \
  /    I    \
 /     T     \
/______U______\
{RESET}""",

    rf"""{CYAN}{BOLD}
      /\
     /  \
    / P  \
   /  Y   \
  /   G    \
  \   I    /
   \  T   /
    \ U  /
     \  /
      \/
{RESET}""",

    rf"""{GREEN}{BOLD}
+-----------------------+
| >_ user@pygitup:~     |
|-----------------------|
| $ init sequence...    |
| [OK] P.Y.G.I.T.U.P.   |
| [OK] Automation       |
+-----------------------+
{RESET}""",

    rf"""{WHITE}{BOLD}
   _-_ 
 /  P  \ 
|   Y   |
|   G   |
 \_ I _/ 
   '-' 
{RESET}""",

    rf"""{RED}{BOLD}
    ________
   / P Y G /|
  /_______/ |
  | I T U | |
  |   P   | /
  |_______|/
{RESET}""",

    rf"""{MAGENTA}{BOLD}
   P-Y
  /   \
 G     I
  \   /
   T-U
    |
    P
{RESET}""",

    rf"""{CYAN}{BOLD}
     _______ 
    /  ___  \ 
   |  ( P )  |
   |   \Y/   |
    \_______/
{RESET}""",

    rf"""{WHITE}{BOLD}
  //  \ /  \\
 //    |    \\
// P Y G I T \\
\\    U P    //
 \\   / \   //
  \\ /   \ //
{RESET}""",

    rf"""{YELLOW}{BOLD}
  / \ 
 / P \ 
|  Y  |
|  G  |
 \ I / 
  \ / 
   |
  / \ 
 / T \ 
|  U  |
|  P  |
 \   / 
  \ / 
{RESET}""",

    rf"""{RED}{BOLD}
   (
  . )
 ( (
  ) )
 ( P )
 ) Y (
(  G  )
 ) I (
(  T  )
 ) U (
(  P  )
 `---'
{RESET}""",

    rf"""{BLUE}{BOLD}
    N
    |
W - P - E
    |
    S
{RESET}""",

    rf"""{CYAN}{BOLD}
    .
   (P)
   (Y)
  (G I)
 (T U P)
   `´
{RESET}""",

    rf"""{WHITE}{BOLD}
  ██████╗ ██╗   ██╗ ██████╗ ██╗████████╗██╗   ██╗██████╗ 
  ██╔══██╗╚██╗ ██╔╝██╔════╝ ██║╚══██╔══╝██║   ██║██╔══██╗
  ██████╔╝ ╚████╔╝ ██║  ███╗██║   ██║   ██║   ██║██████╔╝
  ██╔═══╝   ╚██╔╝  ██║   ██║██║   ██║   ██║   ██║██╔═══╝ 
  ██║        ██║   ╚██████╔╝██║   ██║   ╚██████╔╝██║     
  ╚═╝        ╚═╝    ╚═════╝ ╚═╝   ╚═╝    ╚═════╝ ╚═╝     
  ░░░        ░░░    ░░░░░░░ ░░░   ░░░    ░░░░░░░ ░░░     
{RESET}""",

    rf"""{MAGENTA}{BOLD}
  ______
  | ___ \ 
  | |_/ /
  |  __/
  | |   
  \_|   
   Y 
   G
   I
   T
   U
   P
{RESET}""",

    rf"""{GREEN}{BOLD}
 1 0 1 0 1
 0 P Y G 0
 1 I T U 1
 0 1 P 0 1
{RESET}""",

    rf"""{YELLOW}{BOLD}
   <>
 .::::.
:  PY  :
: G I  :
: T U  :
:  P   :
 '::::'
{RESET}""",

    rf"""{WHITE}{BOLD}
    O
    |
   [|]
    |
    P
    Y
    G
    I
    T
    U
    P
    |
    V
{RESET}""",

    # --- CLASSIC TEXT / FONT BANNERS ---

    rf"""{CYAN}{BOLD}
  _____       _____ _ _   _   _       
 |  __ \     / ____(_) | | | | |      
 | |__) |   | |  __ _| |_| | | |_ __  
 |  ___/    | | |_ | | __| | | | '_ \ 
 | |     _  | |__| | | |_| |_| | |_) |
 |_|    (_)  \_____|_|\__|_|\___/| .__/
                               | |    
                               |_|    
{RESET}""",

    rf"""{MAGENTA}{BOLD}
██████╗ ██╗   ██╗ ██████╗ ██╗████████╗██╗   ██╗██████╗ 
██╔══██╗╚██╗ ██╔╝██╔════╝ ██║╚══██╔══╝██║   ██║██╔══██╗
██████╔╝ ╚████╔╝ ██║  ███╗██║   ██║   ██║   ██║██████╔╝
██╔═══╝   ╚██╔╝  ██║   ██║██║   ██║   ██║   ██║██╔═══╝ 
██║        ██║   ╚██████╔╝██║   ██║   ╚██████╔╝██║     
╚═╝        ╚═╝    ╚═════╝ ╚═╝   ╚═╝    ╚═════╝ ╚═╝     
{RESET}""",

    rf"""{BLUE}{BOLD}
    ____        ______(_) /  / /  / /___
   / __ \__  __/ ____/ / __/ / / / / __ \
  / /_/ / / / / / __/ / /_/ /_/ / / /_/ /
 / .___/\__, /_/___/_/\__/_/\____/_/ .___/
/_/    /____/                   /_/      
{RESET}""",

    rf"""{GREEN}{BOLD}
   ____             __________ __  __  __   
  / __ \__  __     / ____/(_)_/ /_/ / / /___
 / /_/ / / / /    / / __/ / __/ __/ / / / __ \
 / ____/ /_/ /    / /_/ / / /_/ /_/ /_/ / /_/ /
/_/    \__, /     \____/_/\__/_/\____/ .___/ 
      /____/                          /_/      
{RESET}""",

    rf"""{YELLOW}{BOLD}
 _____       _____ _ _   _   _       
|  __ \     / ____(_) | | | | |      
| |__) |   | |  __ _| |_| | | |_ __  
|  ___/    | | |_ | | __| | | | '_ \ 
| |     _  | |__| | | |_| |_| | |_) |
|_|    (_)  \_____|_|\__|_|\___/| .__/
                              | |    
                              |_|    
{RESET}""",

    rf"""{RED}{BOLD}
PYGITUP  >>>  SYSTEM READY
[ P Y G I T U P ]
{RESET}""",

    rf"""{WHITE}{BOLD}
      ___           ___           ___           ___           ___           ___           ___     
     /\  \         |\__\         /::\  \        _\:\  \        \:\  \        /:/  /        /::\  \   
    /::\  \        |:|  |       /::\  \     /\ \:\  \        \:\  \      /:/  /  ___   /:/\:\__\  
   /:/\:\__\       |:|  |      /:/\:\__\    /\ \:\  \       /::\  \   /:/  /  ___   /:/  \/___/  
  /:/  \/__/       |:|__|__   /:/  \/__/    _\:\ \:\  \     /:/\:\__\ /:/__/  /\__\ /:/  /       
 /:/  /            /::::\__\ /:/  /  ___   /\ \:\ \:\__\    /:/\:\__\ /:/__/  /\__\ /:/  /       
 \/__/            /:/~~/~    \/__/  /\__\  \:\ \:\ \/__/    /:/  \/ / \:\  \ /:/  / \/__/        
                 /:/  /            /:/  /   \:\ \:\__\     /:/  /       \:\  /:/  /               
                 \/__/             \/__/     \:\/:/  /     \/__/         \:\/:/  /                
                                              \::/  /                     \::/  /                 
                                               \/__/                       \/__/                  
{RESET}""",

    rf"""{YELLOW}{BOLD}
__________        ________._____________ ____ ___ __________ 
\______   \___.__./  _____/|   \__    _//    |   \______   \
 |     ___<   |  /   \  ___|   | |    | |    |   / |     ___/
 |    |    \___  \    \_\  \   | |    | |    |  /  |    |    
 |____|    / ____|\______  /___| |____| |______/   |____|    
           \/            \/                                  
{RESET}""",

    rf"""{GREEN}{BOLD}
 .----------------.  .----------------.  .----------------.  .----------------.  .----------------.  .----------------.  .----------------. 
| .--. .--.      | || .--.            | || .--.            | || .--.            | || .--.            | || .--.            | || .--.            | 
| | |_/| |_|     | || | (_            | || | (_            | || | (_            | || | (_            | || | (_            | || | (_            | 
| |     | |      | || |   )           | || |   )           | || |   )           | || |   )           | || |   )           | || |   )           | 
| '.___.' |      | || '.__'           | || '.__'           | || '.__'           | || '.__'           | || '.__'           | || '.__'           | 
 '----------------'  '----------------'  '----------------'  '----------------'  '----------------'  '----------------'  '----------------' 
{RESET}""",

    rf"""{BLUE}{BOLD}
  _   _   _   _   _   _   _  
 / \ / \ / \ / \ / \ / \ / \
( P | y | G | i | t | U | p )
 \_/ \_/ \_/ \_/ \_/ \_/ \_/
{RESET}""",

    rf"""{CYAN}{BOLD}
┌─┐┬ ┬┌─┐┬┌┬┐┬ ┬┌─┐
├─┘└┬┘│ ┬│ │ │ │├─┘
┴   ┴ └─┘┴ ┴ └─┘┴  
{RESET}""",

    rf"""{MAGENTA}{BOLD}
      ___           ___           ___     
     /  /\         /  /\         /  /\    
    /  /:/:\       /  /:/:\       /  /:/_   
   /  /:/\:\     /  /:/  \:\   /:/ /::\ 
  /  /:/~/:/    /  /:/ \__\:\ /__/:/ /:/:/
 /__/:/ /:/___ /__/:/ \__\:\ /__/:/ /:/:/\:\
 \  \:\/:::::/ \  \:\ /  /:/ \  \:\/:/~/:/
  \  \::/~~~~   \  \::/:/   \  \::/ /:/
   \  \:\        \  \::/     \__\/ /:
    \  \:\        \  \::/       \__/:/   
     \__\/         \__\/         \__\/    
{RESET}""",

    rf"""{WHITE}{BOLD}
***********************
*  P Y G I T U P  1.0 *
***********************
{RESET}""",

    rf"""{RED}{BOLD}
╔═════════════════════╗
║      PYGITUP        ║
╚═════════════════════╝
{RESET}""",

    rf"""{YELLOW}{BOLD}
  P  Y  G  I  T  U  P  
 [=][=][=][=][=][=][=] 
{RESET}""",

    rf"""{BLUE}{BOLD}
█▀█ █▄█ █▀▀ █ ▀█▀ █ █ █▀█
█▀▀  █  █▄█ █  █  █▄█ █▀▀
{RESET}""",

    rf"""{GREEN}{BOLD}
>>>>> PYGITUP >>>>>
<<<<< AUTOMATION <<<<<
{RESET}""",

    rf"""{RED}{BOLD}
||||| PYGITUP |||||
\\\ AUTOMATION /////
{RESET}""",

    # --- NEW CREATIVE BANNERS ---
    rf"""{CYAN}{BOLD}
   ____  __  ______ _ __  ______  __  __
  / __ \/ / / / __ (_) /_/ /_  / / / / /
 / /_/ / /_/ / /_/ / / __/ / / / /_/ / 
/ .___/\__, /\__, /_/\__/_/ /_/\__,_/  
/_/   /____//____/                     
{RESET}""",
    rf"""{MAGENTA}{BOLD}
  .---. .---.  .---. .---.  .---. .---. .---. 
 /  _  \  _  \/  _  \  _  \/  _  \/  _  \/  _  \
|  (_|  |  |  |  (_|  |  |  |  (_|  |  |  |  (_|  |
 \_____/|__|  |\_____/|__|  |\_____/|__|  |\_____/|
{RESET}""",
    rf"""{BLUE}{BOLD}
    ____  __  ______  ___  ______  __  ____ 
   / __ \/ / / / __ \/_  |/_  /  |/  / __ \
  / /_/ / /_/ / /_/ / / /  / / / /|_/ / /_/ /
 / .___/\__, /\___\_\/_/  /_/_/ /_/ .___/ 
/_/    /____/                   /_/      
{RESET}""",
    rf"""{GREEN}{BOLD}
  ___ ___ ___ ___ ___ ___ ___ 
 | P | Y | G | I | T | U | P |
 |___|___|___|___|___|___|___|
{RESET}""",
    rf"""{YELLOW}{BOLD}
    _    _    _    _    _    _    _ 
   / \  / \  / \  / \  / \  / \  / \
  ( P )( Y )( G )( I )( T )( U )( P )
   \_/  \_/  \_/  \_/  \_/  \_/  \_/ 
{RESET}""",
    rf"""{RED}{BOLD}
   P Y G I T U P
  /-------------/
 /   AUT0MATED /
/-------------/
{RESET}""",
    rf"""{WHITE}{BOLD}
  ╔═╗╦ ╦╔═╗╦╦╔╦╗╦ ╦╔═╗
  ╠═╝╚╦╝║ ╦║║ ║ ║ ║╠═╝
  ╩   ╩ ╚═╝╩╩ ╩ ╚═╝╩  
{RESET}""",
    rf"""{CYAN}{BOLD}
  ⚡ PYGITUP AUTOMATION ⚡
  ----------------------
{RESET}""",
    rf"""{MAGENTA}{BOLD}
   ▄████████  ▄██████▄  ▄███████▄ 
  ███    ███ ███    ███ ███    ███ 
  ███    █▀  ███    ███ ███    ███ 
  ███        ███    ███ ███    ███ 
  ███        ███    ███ ███    ███ 
  ███    █▄  ███    ███ ███    ███ 
  ███    ███ ███    ███ ███    ███ 
  ████████▀   ▀██████▀  ███████▀  
{RESET}""",
    rf"""{BLUE}{BOLD}
  ░P░Y░G░I░T░U░P░
{RESET}""",
    rf"""{GREEN}{BOLD}
  /|/|/| PYGITUP |/|/|/
{RESET}""",
    rf"""{YELLOW}{BOLD}
  [ P ] [ Y ] [ G ] [ I ] [ T ] [ U ] [ P ]
{RESET}""",
    rf"""{RED}{BOLD}
  <<< PYGITUP: VERSION {__version__} >>>
{RESET}""",
    rf"""{WHITE}{BOLD}
  .-. .-. .-. .-. .-. .-. .-. 
 |P| |Y| |G| |I| |T| |U| |P| 
  '-' '-' '-' '-' '-' '-' '-' 
{RESET}""",
    rf"""{CYAN}{BOLD}
  (O) P (O) Y (O) G (O) I (O) T (O) U (O) P (O)
{RESET}""",
    rf"""{MAGENTA}{BOLD}
  * P * Y * G * I * T * U * P *
{RESET}""",
    rf"""{BLUE}{BOLD}
  | P | Y | G | I | T | U | P |
  -----------------------------
{RESET}""",
    rf"""{GREEN}{BOLD}
  ~ ~ ~ P Y G I T U P ~ ~ ~
{RESET}""",
    rf"""{YELLOW}{BOLD}
  {{ P }} {{ Y }} {{ G }} {{ I }} {{ T }} {{ U }} {{ P }}
{RESET}""",
    rf"""{RED}{BOLD}
  / P / Y / G / I / T / U / P /
{RESET}""",
    rf"""{WHITE}{BOLD}
  _P_ _Y_ _G_ _I_ _T_ _U_ _P_
{RESET}""",
    rf"""{CYAN}{BOLD}
  + P + Y + G + I + T + U + P +
{RESET}""",
    rf"""{MAGENTA}{BOLD}
  PY-GIT-UP :: READY
{RESET}""",
    rf"""{BLUE}{BOLD}
  >> PYGITUP <<
{RESET}""",
    rf"""{GREEN}{BOLD}
  [|||||||||||||||||||]
  [ PYGITUP IS READY  ]
  [|||||||||||||||||||]
{RESET}""",
    rf"""{YELLOW}{BOLD}
  ° P ° Y ° G ° I ° T ° U ° P °
{RESET}""",
    rf"""{RED}{BOLD}
  # P # Y # G # I # T # U # P #
{RESET}""",
    rf"""{WHITE}{BOLD}
  = P = Y = G = I = T = U = P =
{RESET}""",
    rf"""{CYAN}{BOLD}
  : P : Y : G : I : T : U : P :
{RESET}""",
    rf"""{MAGENTA}{BOLD}
  ( P ) ( Y ) ( G ) ( I ) ( T ) ( U ) ( P )
{RESET}""",
    rf"""{BLUE}{BOLD}
  < P < Y < G < I < T < U < P <
{RESET}""",
    rf"""{GREEN}{BOLD}
  > P > Y > G > I > T > U > P >
{RESET}""",
    rf"""{YELLOW}{BOLD}
  * PYGITUP *
{RESET}""",

    # --- ACTIVE v2.5 AGENT-NATIVE BANNERS ---
    rf"""{CYAN}{BOLD}
  ╔══════════════════════════════════════╗
  ║  PYGITUP v{__version__}  ·  AGENT READY  ║
  ╚══════════════════════════════════════╝
{RESET}""",

    rf"""{GREEN}{BOLD}
  ┌──────────────────────────────┐
  │ MCP  +  --json  +  SECURITY  │
  │ PYGITUP v{__version__}           │
  └──────────────────────────────┘
{RESET}""",

    rf"""{MAGENTA}{BOLD}
  █  FAIL CLOSED  █  AGENT NATIVE  █
  █      PYGITUP v{__version__}           █
{RESET}""",

    rf"""{BLUE}{BOLD}
  >> 16 TOOLS  ·  5/5 READY  ·  v{__version__} <<
{RESET}""",
]


# Banners that advertise obsolete releases or legacy branding are retained for
# compatibility but removed from the random rotation.
DEPRECATED_MARKERS = (
    "v2.0",
    "AUTOMATION KIT",
    "AUT0MATED",
)

LEGACY_BANNERS = [
    banner for banner in BANNERS
    if any(marker in banner for marker in DEPRECATED_MARKERS)
]
ACTIVE_BANNERS = [
    banner for banner in BANNERS
    if not any(marker in banner for marker in DEPRECATED_MARKERS)
]


def show_banner(index=None, clear=True):
    """Display an active banner.

    Args:
        index: Optional index into ACTIVE_BANNERS for deterministic output.
        clear: Clear the terminal first (disable for non-interactive callers).
    """
    if clear:
        os.system('cls' if os.name == 'nt' else 'clear')

    if index is None:
        banner = random.choice(ACTIVE_BANNERS)
    else:
        banner = ACTIVE_BANNERS[index % len(ACTIVE_BANNERS)]
    
    # Print the ASCII art
    sys.stdout.write(banner + "\n")
    sys.stdout.flush()
    
    # Typewriter effect for the subtitle
    subtitle = f"{WHITE}>>> Effortless GitHub Automation · Agent Ready <<<{RESET}\n"
    for char in subtitle:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(0.01) # Slightly faster for variety
    
    print("-" * 50)
