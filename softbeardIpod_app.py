import logging
import os
from dotenv import load_dotenv
load_dotenv()
from Constants.constants import LOG_DIR,LOG_LEVEL
script_filename = os.path.basename(os.path.abspath(__file__))
log_dirname = os.path.join(LOG_DIR, script_filename.replace('.py', ''))
log_filename = script_filename.replace('.py', '.log')
LOG_FILE_PATH = os.path.join(log_dirname, log_filename)
if not os.path.exists(log_dirname):
    os.makedirs(log_dirname, exist_ok=True)

def setup_root_logger(log_file, level=LOG_LEVEL):
    """Sets up the root logger for the application."""
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)

    # Configure the root logger. `force=True` ensures it works even if
    # another module has implicitly called basicConfig().``
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        filename=log_file,
        filemode='a',
        force=True  # This is the key to overwriting previous config
    )
    
setup_root_logger(LOG_FILE_PATH)
logger = logging.getLogger(__name__)
logger.info("Main application started.")
    
import tkinter as tk
import time
import subprocess
import platform
import socket
# Note: 'select' is imported below if needed in the main loop logic

# Import View components
from View.view import tkinterApp # This is your main view class
from View.view_pages import SearchResultsPage, RootPage # Assuming these are other view-related classes 
from Constants.constants import MENU_PAGE_SIZE, MENU_RENDER_TYPE, NOW_PLAYING_RENDER, SEARCH_RENDER, UDP_IP, UDP_PORT
from View.view import SearchFrame,StartPage,NowPlayingFrame,tkinterApp

# Import Presenter
from Presenter.app_presenter import AppPresenter 

# Import Model components
# Assuming you merged app_state.py into your main app file for initialization as discussed
# If you kept app_state.py as a separate file, import from there:
from Model.app_state import SPOTIFY_SERVICE, DATASTORE 
from select import select # If you need this for your socket logic

SCREEN_TIMEOUT_SECONDS = 60
OS_TYPE = platform.system()

if OS_TYPE == "Darwin":
    UP_KEY_CODE    = 2113992448
    DOWN_KEY_CODE  = 2097215233
    LEFT_KEY_CODE  = 2063660802
    RIGHT_KEY_CODE = 2080438019
    PREV_KEY_CODE  = 855638143
    NEXT_KEY_CODE  = 754974830
    PLAY_KEY_CODE  = 587202672
else:
    UP_KEY_CODE    = 111
    DOWN_KEY_CODE  = 116
    LEFT_KEY_CODE  = 113
    RIGHT_KEY_CODE = 114
    PREV_KEY_CODE  = 0
    NEXT_KEY_CODE  = 0
    PLAY_KEY_CODE  = 0

screen_on = True
def screen_sleep():
    """
    Puts the screen to sleep using the appropriate command for X11 or Wayland.
    """
    global screen_on
    if screen_on:
        logger.info("Attempting to use xset to turn off the screen (X11 fallback).")
        try:
            # Try the xset command first. If it fails, it will raise an exception.
            subprocess.run(['xset', '-display', ':0', 'dpms', 'force', 'off'], check=True, stderr=subprocess.PIPE)
            logger.info("Successfully used xset to turn off the screen.")
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("xset failed or not found. Attempting to use dbus (Wayland method).")
            try:
                # Fallback to dbus for Wayland sessions, or if xset isn't working.
                subprocess.run(['dbus-send', '--session', '--dest=org.gnome.ScreenSaver',
                                '--type=method_call', '/org/gnome/ScreenSaver',
                                'org.gnome.ScreenSaver.SetActive', 'boolean:true'], check=True)
                logger.info("Successfully used dbus to blank the screen.")
            except (subprocess.CalledProcessError, FileNotFoundError) as e:
                logger.error(f"Error blanking screen via dbus: {e}")
                logger.error("Could not find a command to turn off the screen.")
        
        screen_on = False

def screen_wake():
    """
    Wakes the screen up. This command works for both X11 and Wayland.
    """
    global screen_on
    if not screen_on:
        logger.info("Waking the screen.")
        try:
            # Wake the display by simulating a mouse move. Works for both.
            # Using 'check=False' for the xset command prevents errors on Wayland.
            subprocess.run(['xset', '-display', ':0', 'dpms', 'force', 'on'], check=False)
            
            # xdotool simulates user input, which reliably wakes a Wayland display.
            subprocess.run(['xdotool', 'mousemove_relative', '1', '1'], check=True)
            time.sleep(0.1)
            subprocess.run(['xdotool', 'mousemove_relative', '-1', '-1'], check=True)
            
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            logger.error(f"Error waking screen: {e}")
            logger.error("xdotool not found. Mouse movement may not wake Wayland displays.")
        
        screen_on = True

def processInput(app, input):
    global wheel_position, last_button, last_interaction
    position = input[2]
    button = input[0]
    button_state = input[1]
    if button == 29 and button_state == 0:
        wheel_position = -1
    elif wheel_position == -1:
        wheel_position = position
    elif position % 2 != 0:
        pass
    elif wheel_position <=1 and position > 44:
        onDownPressed()
        wheel_position = position
    elif wheel_position >=44 and position < 1:
        onUpPressed()
        wheel_position = position
    elif abs(wheel_position - position) > 6:
        wheel_position = -1
    elif wheel_position > position:
        onDownPressed()
        wheel_position = position
    elif wheel_position < position:
        onUpPressed()
        wheel_position = position
    
    if button_state == 0:
        last_button = -1
    elif button == last_button:
        pass
    elif button == 7:
        onSelectPressed()
        last_button = button
    elif button == 11:
        onBackPressed()
        last_button = button
    elif button == 10:
        onPlayPressed()
        last_button = button
    elif button == 8:
        onNextPressed()
        last_button = button
    elif button == 9:
        onPrevPressed()
        last_button = button
    
    now = time.time()
    if (now - last_interaction > SCREEN_TIMEOUT_SECONDS):
        logger.info("waking")
        screen_wake()
    last_interaction = now

    # app.frames[StartPage].set_list_item(0, "Test") 

def onKeyPress(event):
    c = event.keycode
    if (c == UP_KEY_CODE):
        onUpPressed()
    elif (c == DOWN_KEY_CODE):
        onDownPressed()
    elif (c == RIGHT_KEY_CODE):
        onSelectPressed()
    elif (c == LEFT_KEY_CODE):
        onBackPressed()
    elif (c == NEXT_KEY_CODE):
        onNextPressed()
    elif (c == PREV_KEY_CODE):
        onPrevPressed()
    elif (c == PLAY_KEY_CODE):
        onPlayPressed()
    else:
        logger.warning("unrecognized key: ", c)

def update_search(q, ch, loading, results):
    global app, page
    search_page = app.frames[SearchFrame]
    if (results is not None):
        page.render().unsubscribe()
        page = SearchResultsPage(page, results)
        render(app, page.render())
    else:
        search_page.update_search(q, ch, loading)

def render_search(app, search_render):
    app.show_frame(SearchFrame)
    search_render.subscribe(app, update_search)

def render_menu(app, menu_render):
    app.show_frame(StartPage)
    page = app.frames[StartPage]
    if(menu_render.total_count > MENU_PAGE_SIZE):
        page.show_scroll(menu_render.page_start, menu_render.total_count)
    else:
        page.hide_scroll()
    for (i, line) in enumerate(menu_render.lines):
        page.set_list_item(i, text=line.title, line_type = line.line_type, show_arrow = line.show_arrow) 
    page.set_header(menu_render.header, menu_render.now_playing, menu_render.has_internet)

def update_now_playing(now_playing):
    frame = app.frames[NowPlayingFrame]
    frame.update_now_playing(now_playing)

def render_now_playing(app, now_playing_render):
    app.show_frame(NowPlayingFrame)
    now_playing_render.subscribe(app, update_now_playing)

def render(app, render):
    if (render.type == MENU_RENDER_TYPE):
        render_menu(app, render)
    elif (render.type == NOW_PLAYING_RENDER):
        render_now_playing(app, render)
    elif (render.type == SEARCH_RENDER):
        render_search(app, render)

def onPlayPressed():
    global page, app
    page.nav_play()
    render(app, page.render())
    
def onSelectPressed():
    global page, app
    if (not page.has_sub_page):
        return
    page.render().unsubscribe()
    page = page.nav_select()
    render(app, page.render())

def onBackPressed():
    global page, app
    previous_page = page.nav_back()
    if (previous_page):
        page.render().unsubscribe()
        page = previous_page
        render(app, page.render())
    
def onNextPressed():
    global page, app
    page.nav_next()
    render(app, page.render())

def onPrevPressed():
    global page, app
    page.nav_prev()
    render(app, page.render())

def onUpPressed():
    global page, app
    page.nav_up()
    render(app, page.render())

def onDownPressed():
    global page, app
    page.nav_down()
    render(app, page.render())
   
# Driver Code 
page = RootPage(None)
app = tkinterApp() 
render(app, page.render())
app.overrideredirect(True)
app.overrideredirect(False)
sock = socket.socket(socket.AF_INET, # Internet
                     socket.SOCK_DGRAM) # UDP
sock.bind((UDP_IP, UDP_PORT))
sock.setblocking(0)
socket_list = [sock]
loop_count = 0

def main():
    root = tk.Tk()
    root.title("softbeardIpod")
    
    app = tkinterApp() 
    
    # 3. Initialize the Presenter, linking the View and Model
    # The Presenter handles all interaction logic
    presenter = AppPresenter(app, SPOTIFY_SERVICE, DATASTORE)
    
    # 4. Tie the view to the presenter (if the view needs to call presenter methods)
    app.set_presenter(presenter)

    # 5. Start the application flow (e.g., initial data load, login check)
    presenter.on_app_start()

       # 6. Integrate the network loop into the Tkinter main loop
    # We define the network update loop function right here or in the view/presenter
    
    # Let's put the network polling loop logic in the Presenter or View
    # For now, we'll use a simple placeholder if it must stay here:
    def update_network_and_screen():
        # This function runs every 100ms (adjust the time as needed)
        try:
            # Replace global references with better scope management
            # For demonstration, keeping the global references for your existing code
            global app, page, loop_count, last_interaction, screen_on, socket_list, processInput
            
            read_sockets = select(socket_list, [], [], 0)[0] # Assuming socket_list is defined
            for socket in read_sockets:
                data = socket.recv(128)
                processInput(app, data) # Assuming processInput is defined
            
            # ... (screen timeout logic, render logic) ...
            
        except Exception as e:
            logger.error(f"Error in network update loop: {e}")
        finally:
            # Reschedule this function to run again after a short delay
            root.after(100, update_network_and_screen) 
    
    # Start the periodic network updates
    update_network_and_screen() # Uncomment this if you need the network loop

    # 7. Start the main Tkinter event loop. This blocks until the window closes.
    app.mainloop()

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv() 
    main()