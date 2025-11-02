# app_presenter.py
import logging
from Presenter.view_interface import ISpotifyView
# Import the Model components (services and datastore)
from Model.spotify_service import SpotifyService 
from Model.app_state import SPOTIFY_SERVICE, DATASTORE
import time
from Model.system_utils import UP_KEY_CODE,DOWN_KEY_CODE,RIGHT_KEY_CODE,LEFT_KEY_CODE,NEXT_KEY_CODE,PREV_KEY_CODE,PLAY_KEY_CODE
from Model.system_utils import screen_wake
from Constants.constants import MENU_PAGE_SIZE, MENU_RENDER_TYPE, NOW_PLAYING_RENDER, SEARCH_RENDER, UDP_IP, UDP_PORT
logger = logging.getLogger(__name__)
from View.view import SearchFrame, StartPage, NowPlayingFrame
from View.view_pages import SearchResultsPage,RootPage

class AppPresenter:
    def __init__(self, view: ISpotifyView, app_instance):
        self.view = view
        # Initialize instance variables to replace globals
        self.app_instance = app_instance  # Reference to the main TkinterApp instance
        self.current_page = None # Manages the current menu/page logic
        self.last_interaction = time.time()
        self.SCREEN_TIMEOUT_SECONDS = 60
        self.wheel_position = -1
        self.last_button = -1

    def on_app_start(self):
        """
        Initiates the application's starting sequence. 
        This is the logical entry point for the app flow.
        """
        logger.info("Application starting: Initializing first page.")
        # Create the initial "Page" object (which seems to manage your UI logic)
        self.current_page = RootPage(None) 
        
        # Tell the View (via self.render) how to display the first page
        # Assuming RootPage().render() returns an object your render() method understands
        self.render(self.current_page.render())

    def process_input_event(self, input_data): # input_data is the bytes from the socket
        
        now = time.time()
        if (now - self.last_interaction > self.SCREEN_TIMEOUT_SECONDS):
            logger.info("waking screen")
            screen_wake()
        self.last_interaction = now
        
        # Unpack the raw input data using indices [0], [1], [2]
        button = input_data[0]
        button_state = input_data[1]
        position = input_data[2] # Use 'position' as the variable name

        # --- Wheel Logic (uses instance variables self.wheel_position) ---
        if button == 29 and button_state == 0:
            self.wheel_position = -1
        elif self.wheel_position == -1:
            self.wheel_position = position
        elif position % 2 != 0:
            pass
        elif self.wheel_position <=1 and position > 44:
            self.on_down_pressed()
            self.wheel_position = position
        elif self.wheel_position >=44 and position < 1:
            self.on_up_pressed()
            self.wheel_position = position
        elif abs(self.wheel_position - position) > 6:
            self.wheel_position = -1
        elif self.wheel_position > position:
            self.on_down_pressed()
            self.wheel_position = position
        elif self.wheel_position < position:
            self.on_up_pressed()
            self.wheel_position = position
        
        # --- Button Logic (uses instance variables self.last_button) ---
        if button_state == 0:
            self.last_button = -1
        elif button == self.last_button:
            pass
        elif button == 7:
            self.on_select_pressed()
            self.last_button = button
        elif button == 11:
            self.on_back_pressed()
            self.last_button = button
        elif button == 10:
            self.on_play_pressed()
            self.last_button = button
        elif button == 8:
            self.on_next_pressed()
            self.last_button = button
        elif button == 9:
            self.on_prev_pressed()
            self.last_button = button

    def process_input_event(self, app_instance, input_data):
        """Maps raw input data to specific actions (Up, Down, Select, Back, etc.)."""
        #self.app_instance = app_instance # Keep reference to the main app

        now = time.time()
        if (now - self.last_interaction > self.SCREEN_TIMEOUT_SECONDS):
            logger.info("waking screen")
            screen_wake()
        self.last_interaction = now
        
        position, button, button_state = input_data[2], input_data[0], input_data[1]

        # ... (Your existing wheel and button logic goes here, 
        #      calling self.on_up_pressed() and self.on_select_pressed() etc.) ...
        # Example:
        if button == 7:
            self.on_select_pressed()
            self.last_button = button
        # ... (add all your other button logic here)
        pass
    
    def onKeyPress(self,event):
        c = event.keycode
        if (c == UP_KEY_CODE):
            self.on_up_pressed()
        elif (c == DOWN_KEY_CODE):
            self.on_down_pressed()
        elif (c == RIGHT_KEY_CODE):
            self.on_select_pressed()
        elif (c == LEFT_KEY_CODE):
            self.on_back_pressed()
        elif (c == NEXT_KEY_CODE):
            self.on_next_pressed()
        elif (c == PREV_KEY_CODE):
            self.on_prev_pressed()
        elif (c == PLAY_KEY_CODE):
            self.on_play_pressed()
        else:
            logger.warning("unrecognized key: ", c)

    # --- Methods for Presentation Logic & Rendering (Moved from the main file) ---
    # These methods should replace the global functions they are based on.

    def update_search_view(self, query, active_char, loading, results=None):
        """Decides whether to update the SearchFrame or switch to SearchResultsPage."""
        search_page = self.app_instance.frames[SearchFrame]
        if (results is not None):
            self.current_page.render().unsubscribe()
            self.current_page = SearchResultsPage(self.current_page, results)
            self.render(self.app_instance, self.current_page.render())
        else:
            search_page.update_search(query, active_char, loading)

    def render_menu_view(self, menu_render):
        """Renders the menu based on the menu_render object provided by the Model/Page logic."""
        self.app_instance.show_frame(StartPage)
        page = self.app_instance.frames[StartPage]
        if(menu_render.total_count > MENU_PAGE_SIZE):
            page.show_scroll(menu_render.page_start, menu_render.total_count)
        else:
            page.hide_scroll()
        for (i, line) in enumerate(menu_render.lines):
            page.set_list_item(i, text=line.title, line_type = line.line_type, show_arrow = line.show_arrow) 
        page.set_header(menu_render.header, menu_render.now_playing, menu_render.has_internet)

    def update_now_playing_view(self, now_playing):
        frame = self.app_instance.frames[NowPlayingFrame]
        frame.update_now_playing(now_playing)

    def render_now_playing_view(self, now_playing_render):
        self.app_instance.show_frame(NowPlayingFrame)
        now_playing_render.subscribe(self.app_instance, self.update_now_playing_view)

    def render(self, render_object):
        """Main rendering orchestrator."""
        # Use self.app_instance consistently
        if (render_object.type == MENU_RENDER_TYPE):
            self.render_menu_view(render_object)
        elif (render_object.type == NOW_PLAYING_RENDER):
            self.render_now_playing_view(render_object)
        elif (render_object.type == SEARCH_RENDER):
            self.update_search_view(render_object.query, render_object.active_char, render_object.loading, render_object.results)

    # --- Methods for Navigation/Page Logic ---
    # These replace the global on[Action]Pressed functions

    def on_play_pressed(self):
        self.current_page.nav_play()
        self.render(self.current_page.render())
        
    def on_select_pressed(self):
        if (not self.current_page.has_sub_page): return
        self.current_page.render().unsubscribe()
        self.current_page = self.current_page.nav_select()
        self.render(self.current_page.render())

    def on_back_pressed(self):
        previous_page = self.current_page.nav_back()
        if (previous_page):
            self.current_page.render().unsubscribe()
            self.current_page = previous_page
            self.render(self.current_page.render())
        
    def on_next_pressed(self):
        self.current_page.nav_next()
        self.render(self.current_page.render())

    def on_prev_pressed(self):
        self.current_page.nav_prev()
        self.render(self.current_page.render())

    def on_up_pressed(self):
        self.current_page.nav_up()
        self.render(self.current_page.render())

    def on_down_pressed(self):
        self.current_page.nav_down()
        self.render(self.current_page.render())