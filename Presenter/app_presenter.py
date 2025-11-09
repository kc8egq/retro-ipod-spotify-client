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
from View.view_pages import SearchResultsPage,RootPage,SearchPage,NowPlayingPage,MenuPage
from Model.system_utils import run_async_task
from Model.domain_objects import UserTrack,UserPlaylist,UserAlbum,NowPlayingInfo,UserDevice
    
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
        self.datastore = DATASTORE
        self.spotify_service = SPOTIFY_SERVICE
        self.current_page = None

    def on_app_start(self):
        """
        Initiates the application's starting sequence. 
        This is the logical entry point for the app flow.
        """
        logger.info("Application starting: Initializing cache and first page.")
        self.load_initial_data_cache() 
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
        search_frame_instance = self.app_instance.frames[SearchFrame]

        search_frame_instance.update_search(query, active_char, loading)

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
        """Main rendering orchestrator: switches Tkinter frames."""
        
        # Check the type of the current page object to decide which frame to show
        if isinstance(self.current_page, SearchPage):
            self.app_instance.show_frame(SearchFrame) 
            self.update_search_view(render_object.query, render_object.active_char, render_object.loading, render_object.results)        
        elif isinstance(self.current_page, NowPlayingPage):
            self.app_instance.show_frame(NowPlayingFrame) # <-- This switches the frame
            self.render_now_playing_view(render_object)
        elif isinstance(self.current_page, NowPlayingPage):
            self.app_instance.show_frame(NowPlayingFrame) 
            
            # --- THIS IS THE CRITICAL BIT ---
            # 'render_object' is the NowPlayingRendering instance returned by NowPlayingPage.render()
            # We call 'subscribe' on it, passing the main Tkinter app instance
            # and the local Presenter method responsible for updating the UI widgets.
            
            self.app_instance.after_cancel(render_object.after_id) # Cancel previous after loop
            
            # Assuming 'self.render_now_playing_view' is the function that physically updates Tkinter labels/widgets
            render_object.subscribe(self.app_instance, self.render_now_playing_view)
            
            logger.info("Subscribed to NowPlayingRendering updates.")
        elif isinstance(self.current_page, MenuPage):
             self.app_instance.show_frame(StartPage) # Assuming StartPage is your generic menu frame
             self.render_menu_view(render_object)
        else:
             logger.warning(f"Unknown page type encountered: {type(self.current_page)}")


    # --- Methods for Navigation/Page Logic ---
    # These replace the global on[Action]Pressed functions

    def on_play_pressed(self):
        self.current_page.nav_play()
        self.render(self.current_page.render())
        
    def on_select_pressed(self):
        # Check if we are currently on the SearchPage
        if isinstance(self.current_page, SearchPage):
            query = self.current_page.live_render.query
            
            # Use the Presenter's access to the Model/Service to execute the async task
            logger.info(f"Presenter initiating async search for query: {query}")
            
            # Define a callback method that runs when the search is finished
            def search_callback(results):
                # This function needs to be able to access the main Tkinter thread
                # This gets complicated, so we define the callback logic inside the presenter
                self.handle_search_results(results)

            # Use the utility function to run the actual search function in the background
            run_async_task(
                task_func=lambda: self.spotify_service.search(query), # Assuming spotify_service.search() exists
                callback_func=search_callback
            )
            
            if (not self.current_page.has_sub_page): 
                logger.info(f"Cannot navigate. Page '{self.current_page.header}' has no sub-page (no data?).")
                return 
            # The Presenter handles the loading state update for the View
            self.current_page.live_render.loading = True
            self.render(self.current_page.render())

            return # Stop here, don't navigate yet

        # If not on SearchPage, use the default navigation logic
        logger.info(f"Navigating away from {self.current_page.header} via select press.")
        
        if (not self.current_page.has_sub_page): 
            logger.info(f"Cannot navigate. Page '{self.current_page.header}' has no sub-page (no data?).")
            return # Exit if the page is a leaf node

        # Unsubscribe the old page (if needed by your system)
        self.current_page.render().unsubscribe()
        
        # Get the new page object
        self.current_page = self.current_page.nav_select()

        # Check if the selection actually returned a page (it should for ArtistsPage)
        if self.current_page:
            logger.info(f"Successfully navigated to: {self.current_page.header}. Triggering view update.")
            # Call your presenter's main render method which uses the current_page state
            self.render(self.current_page.render())
        else:
            logger.warning("Navigation select returned None, staying on current page.")
            
    # Add a method to handle results when the async task finishes
    def handle_search_results(self, results):
        self.current_page.live_render.loading = False
        self.current_page.live_render.results = results
        # Decide here whether to navigate to SearchResultsPage or stay on SearchPage
        # ... (You have logic in update_search_view that handles this branch)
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

    def load_initial_data_cache(self):
        """Loads necessary data into the cache asynchronously on startup."""
        logger.info("Starting initial data cache load...")
        
        # Example: Load artists and albums immediately
        # These methods within DATASTORE/SPOTIFY_SERVICE should ideally handle
        # fetching and caching the data.
        SPOTIFY_SERVICE.fetch_followed_artists_and_cache()
        #SPOTIFY_SERVICE.fetch_followed_albums_and_cache()
        SPOTIFY_SERVICE.fetch_user_playlists_and_cache()
        
        # Or perhaps the Spotify Service handles the fetch and the Datastore handles the storage
        # self.spotify_service.fetch_and_cache_artists() 
        
        logger.info("Finished initial data cache load.")
        
    def get_now_playing(self):
        if not SPOTIFY_SERVICE.sp.current_user_playing_track(): # Example condition for nothing playing
            # Assuming you have an instance variable, for example, self.now_playing_info
            # If 'self.now_playing_info' is your instance:
            NowPlayingInfo.set_error("Nothing currently playing on Spotify. Start music to connect.") 
            return # Or handle the error as needed

        # The API call is here, it might return None if nothing is playing
        response = SPOTIFY_SERVICE.current_playback(additional_types='episode')
        # Add this check to handle the 'NoneType' error
        if response is None:
            logger.info("No music is currently playing or API call failed. Response was None.")
            # Optional: Add logic here to clear UI elements or set a default state
            NowPlayingInfo.set_error("Nothing currently playing on Spotify. Start music to connect.")
            return # Exit the function early

        NowPlayingInfo.set_error(None) 
        NowPlayingInfo.currently_playing_type = response['currently_playing_type']
        
        if (NowPlayingInfo.currently_playing_type == 'episode'):
            logger.info("Episode Playing Currently")
            return self.get_now_playing_episode(response = response)
        elif (NowPlayingInfo.currently_playing_type == 'track'):
            logger.info("Episode Playing Track")
            return self.get_now_playing_track(response = response)
        else:
            logger.info(f"Unknown media type: {NowPlayingInfo.currently_playing_type}")
            NowPlayingInfo.set_error(f"Unknown media type: {NowPlayingInfo.currently_playing_type}")

    
    def periodic_now_playing_update(self):
        """Fetches and updates the 'now playing' information."""
        logger.info("Running periodic now playing update.")
        # This call is now correct
        self.get_now_playing()
        
        # Reschedule this function
        self.app_instance.after(15000, self.periodic_now_playing_update)    

        

    # 3. Corrected track helper method (ADDED 'self')
    def get_now_playing_track(self, response=None):
        if not response or not response.get('item'):
            return None

        #context = response.get('context')
        track = response['item']
        track_uri = track['uri']
        artist = track['artists'][0]['name']
        track = response['item']
        NowPlayingInfo.title = track['name']
        NowPlayingInfo.name = track['name']
        NowPlayingInfo.track_uri = track_uri
        NowPlayingInfo.artist = artist
        NowPlayingInfo.album = track['album']['name']
        NowPlayingInfo.duration = track['duration_ms']
        NowPlayingInfo.is_playing = response['is_playing']
        NowPlayingInfo.progress = response['progress_ms']
        NowPlayingInfo.context_name = None
        NowPlayingInfo.track_index = -1
        NowPlayingInfo.timestamp = time.time()
        NowPlayingInfo.total_episodes = track['album']['total_tracks']

        # data_dict = {
        #     'title': track['name'],
        #     'name': track['name'],
        #     'track_uri:': track_uri,
        #     'artist': artist,
        #     'album': track['album']['name'],
        #     'duration': track['duration_ms'],
        #     'is_playing': response['is_playing'],
        #     'progress': response['progress_ms'],
        #     'context_name': None,
        #     'track_index': -1,
        #     'timestamp': time.time(),
        #     'total_episodes': track['album']['total_tracks']            
        # }

        # info = NowPlayingInfo(**data_dict)
        # logger.info(f"Joe Boo say,: {info}")

        # context_type = context.get('type')
        # if context_type == 'playlist':
        #     uri = context.get('uri')
        #     if uri:
        #         # 1. Try to get playlist and tracks from Redis first
        #         # Check your datastore implementation for exact method names (snake_case assumed)
        #         playlist_data = DATASTORE.get_playlist_uri(uri) 
                
        #         playlist = None
        #         tracks = None
        #         if playlist_data:
        #             playlist = playlist_data.get('playlist')
        #             tracks = playlist_data.get('tracks')
                    
        #         # 2. If not in Redis, fetch from Spotify and store it
        #         if not playlist:
        #             # CALL HELPER WITH self.
        #             playlist_obj, fetched_tracks = self.get_playlist(uri.split(":")[-1])
        #             if playlist_obj:
        #                 # Check your datastore implementation for exact method names (snake_case assumed)
        #                 DATASTORE.set_playlist(playlist_obj, fetched_tracks)
        #                 playlist = playlist_obj
        #                 tracks = fetched_tracks
        #             else:
        #                 logger.warning(f"Playlist with URI {uri} could not be fetched.")
                
        #         # 3. If a playlist was found (either from Redis or Spotify), process it
        #         if playlist:
        #             # ... (rest of playlist logic remains same) ...
        #             pass

        # elif context_type == 'album':
        #     uri = context.get('uri')
        #     if uri:
        #         # Try to get album and tracks from Redis first
        #         # Check your datastore implementation for exact method names (snake_case assumed)
        #         album_data = DATASTORE.get_album_uri(uri)
                
        #         album = None
        #         tracks = None
        #         if album_data:
        #             album = album_data.get('album')
        #             tracks = album_data.get('tracks')
                
        #         # If not in Redis, fetch from Spotify and store it
        #         if not album:
        #             # CALL HELPER WITH self.
        #             album_obj, fetched_tracks = self.get_album(uri.split(":")[-1])
        #             if album_obj:
        #                 # Check your datastore implementation for exact method names (snake_case assumed)
        #                 DATASTORE.set_album(album_obj, fetched_tracks)
        #                 album = album_obj
        #                 tracks = fetched_tracks
        #             else:
        #                 logger.warning(f"Album with URI {uri} could not be fetched.")
                
        #         # If a valid album was found, process it
        #         if album:
        #             # ... (rest of album logic remains same) ...
        #             pass


    # 4. Corrected episode helper method (ADDED 'self')
    def get_now_playing_episode(self, response = None):
        logger.info(f"Response: {response['currently_playing_type']}")
        if(not response or not response['item']):
            return None
        episode = response['item']
        publisher = episode['show']['publisher']
        NowPlayingInfo.title = episode['show']['name']
        NowPlayingInfo.name = episode['name']
        NowPlayingInfo.track_uri = episode['uri']
        NowPlayingInfo.artist = publisher
        NowPlayingInfo.album = episode['show']['name']
        NowPlayingInfo.duration = episode['duration_ms']
        NowPlayingInfo.is_playing = response['is_playing']
        NowPlayingInfo.progress = response['progress_ms']
        NowPlayingInfo.context_name = publisher
        NowPlayingInfo.track_index = -1
        NowPlayingInfo.timestamp = time.time()
        NowPlayingInfo.total_episodes = episode['show']['total_episodes']
    
        # data_dict = {
        #     'title': episode['show']['name'],
        #     'name': episode['name'],
        #     'track_uri:': episode['uri'],
        #     'artist': publisher,
        #     'album': episode['show']['name'],
        #     'duration': episode['duration_ms'],
        #     'is_playing': response['is_playing'],
        #     'progress': response['progress_ms'],
        #     'context_name': publisher,
        #     'track_index': -1,
        #     'timestamp': time.time(),
        #     'total_episodes': episode['show']['total_episodes']           
        # }

        # info = NowPlayingInfo(**data_dict)
        # logger.info(f"Joe Boo say,: {info}")
    # 5. Corrected playlist retrieval method (ADDED 'self')
    def get_playlist(self, id):
        try:
            results = SPOTIFY_SERVICE.playlist(id)
        except Exception as e: # Catch generic exception just in case SpotifyException isn't imported
            logger.error(f"Failed to fetch playlist {id}: {e}")
            return None, []

        if results is None:
            logger.warning(f"Spotify API returned None for playlist {id}.")
            return None, []
            
        tracks = []
        for _, item in enumerate(results['tracks']['items']):
            track = item['track']
            tracks.append(UserTrack(track['name'], track['artists'][0]['name'], track['album']['name'], track['uri']))    
        return (UserPlaylist(results['name'], 0, results['uri'], len(tracks)), tracks)

    # 6. Corrected album retrieval method (ADDED 'self')
    def get_album(self, id):
        results = SPOTIFY_SERVICE.album(id)
        album = results['name']
        artist = results['artists'][0]['name']
        tracks = []
        for _, item in enumerate(results['tracks']['items']):
            tracks.append(UserTrack(item['name'], artist, album, item['uri']))
        return (UserAlbum(results['name'], artist, len(tracks), results['uri']), tracks)

    def toggle_play_playback(self):
        """Toggles the current playback state via the Model/Spotify Client."""
        logger.info("Toggling Playback State.")
        logger.debug(f"Active device id:{DATASTORE.get_active_device_from_cache()}")
        
        current_playback_state = SPOTIFY_SERVICE.current_playback()
        if current_playback_state:
            if current_playback_state['is_playing']:
                logger.info("Playback is active, attempting to pause.")
                SPOTIFY_SERVICE.pause_playback(DATASTORE.get_active_device_from_cache())
            else:
                
                logger.info("Playback is paused, attempting to play/resume.")
                SPOTIFY_SERVICE.start_playback(device_id=DATASTORE.get_active_device_from_cache(),
                                               context_uri=None,
                                               uris=[NowPlayingInfo.track_uri],
                                               offset=None,
                                               position_ms=NowPlayingInfo.progress) 
        else:
            logger.warning("Could not determine playback state. Cannot toggle.")

    def on_play_pressed(self):
        """Handle the physical 'Play' button press from the View."""
        logger.debug("Physical Play button pressed.")
        
        # Instead of calling self.current_page.nav_play(), 
        # we call the new, centralized Presenter method:
        self.toggle_play_playback() 

        # We might still need the nav_play call for pages where 'play' means 
        # "start the highlighted item right now" (like a menu page). 
        # If the button *only* means toggle play/pause globally, remove the nav_play() call entirely.

        # If you keep the nav_play call for specific menu behavior, 
        # we still need to fix the AttributeError in the View by adding the placeholder:
        # self.current_page.nav_play() 
        
    # def periodic_update_devices(self):
    #     logger.info("Running periodic devices update.")
    #     # This call is now correct
    #     self.get_update_devices()
        
    #     # Reschedule this function
    #     self.app_instance.after(15000, self.periodic_update_devices)
    
    def periodic_update_devices(self):
        logger.info("Running periodic devices update.")
        # This call is now correct
        self.get_update_devices()
        
        # Reschedule this function
        self.app_instance.after(15000, self.periodic_update_devices)
    
    def get_update_devices(self): 
        # (Your existing, working get_update_devices method)
        response = SPOTIFY_SERVICE.devices()
        for index, device in enumerate(response['devices']):
            logger.info(f"Caching Device Name: {device['name']}")
            # ... (rest of your device object creation) ...
            device_object = UserDevice(
                device['id'], device['is_active'], device['is_private_session'],
                device['is_restricted'], device['name'], device['type'],
                device['volume_percent'], device['supports_volume']
            )
            DATASTORE.set_user_device(device_object)
            