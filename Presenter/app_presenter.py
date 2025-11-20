# app_presenter.py
import logging
from Model.current_users_playlist_service import CurrentUsersPlaylistService
from Model.current_users_shows_service import CurrentUsersShowsService
from Presenter.view_interface import ISpotifyView
from Model.app_state import SPOTIFY_SERVICE, DATASTORE
import time
from Model.system_utils import UP_KEY_CODE,DOWN_KEY_CODE,RIGHT_KEY_CODE,LEFT_KEY_CODE,NEXT_KEY_CODE,PREV_KEY_CODE,PLAY_KEY_CODE
from Model.system_utils import screen_wake
from Constants.constants import MENU_PAGE_SIZE
logger = logging.getLogger(__name__)
from View.view import SearchFrame, StartPage, NowPlayingFrame
from View.view_pages import AlbumsPage, AlbumsTracks, ArtistsPage, ArtistsTopTracks, PlaylistsPage, SearchResultsPage,RootPage,SearchPage,NowPlayingPage,MenuPage,PlaylistTracks, ShowsPage, SingleShow
from Model.system_utils import run_async_task
from Model.domain_objects import CurrentUsersPlaylists, SavedAlbums, ShowEpisodes, UserSavedShows, UserTrack,UserPlaylist,UserDevice,GetPlaybackState
from Model.playback_service import PlaybackService
from Model.artist_service import ArtistService
from Model.album_service import AlbumService
    
class AppPresenter:
    def __init__(self, view: ISpotifyView, app_instance =None):
        self._view = view
        self.app_instance = app_instance
        self.current_page = None 
        self.last_interaction = time.time()
        self.SCREEN_TIMEOUT_SECONDS = 60
        self.wheel_position = -1
        self.last_button = -1
        self.datastore = DATASTORE
        self.spotify_service = SPOTIFY_SERVICE
        self.playback_service = PlaybackService(SPOTIFY_SERVICE)
        self.artist_service =  ArtistService(SPOTIFY_SERVICE)
        self.albums_service =  AlbumService(SPOTIFY_SERVICE)
        self.current_users_playlist_service = CurrentUsersPlaylistService(SPOTIFY_SERVICE)
        self.current_users_shows_service = CurrentUsersShowsService(SPOTIFY_SERVICE)
        self.playback_state = None 


    def switch_to_search_view(self):
        from View.view import SearchFrame

    def handle_user_login_success(self):
        from View.view import StartPage
        
    def get_now_playing(self):
        from View.view import NowPlayingFrame
        
        
    def on_app_start(self):
        """
        Initiates the application's starting sequence. 
        This is the logical entry point for the app flow.
        """
        logger.info("Application starting: Initializing cache and first page.")
        #self.load_initial_data_cache() 
        self.current_page = RootPage(None)         
        self.render(self.current_page.render())
        validated_artists_data = self.load_artists_data_cache() 
        validated_albums_data = self.load_albums_data_cache()
        validated_playlist_data = self.load_playlist_data_cache()
        validated_shows_data = self.load_shows_data_cache()
        for page in self.current_page.get_pages():
            if isinstance(page, ArtistsPage):
                page.update_artists_data(validated_artists_data)
            if isinstance(page, AlbumsPage):
                page.update_albums_data(validated_albums_data)
            if isinstance(page, PlaylistsPage):
                page.update_playlist_data(validated_playlist_data)
            if isinstance(page, ShowsPage):
                page.update_shows_data(validated_shows_data)    
        # 4. Continue with rendering the page
        self.render(self.current_page.render())

    def process_input_event(self, input_data):
        
        now = time.time()
        if (now - self.last_interaction > self.SCREEN_TIMEOUT_SECONDS):
            logger.info("waking screen")
            screen_wake()
        self.last_interaction = now
        
        button = input_data[0]
        button_state = input_data[1]
        position = input_data[2] 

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

    # def process_input_event(self, app_instance, input_data):
    #     """Maps raw input data to specific actions (Up, Down, Select, Back, etc.)."""

    #     now = time.time()
    #     if (now - self.last_interaction > self.SCREEN_TIMEOUT_SECONDS):
    #         logger.info("waking screen")
    #         screen_wake()
    #     self.last_interaction = now
        
    #     position, button, button_state = input_data[2], input_data[0], input_data[1]

    #     if button == 7:
    #         self.on_select_pressed()
    #         self.last_button = button
    #     pass
    
    def onKeyPress(self,event):
        logger.info(f"Key pressed: {event.keysym} (Char: {event.char})") 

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
        
        # --- MODIFIED LOGIC ---

        # Determine the current playback status from the available presenter state
        is_playing_status = None 
        if self.playback_state: 
            is_playing_status = self.playback_state.is_playing
        # NOTE: If self.playback_state is None, is_playing_status remains None/default

        # Pass the 'is_playing' status explicitly to the set_header method
        # Ensure your set_header method signature in StartPage accepts 'is_playing' as a parameter
        page.set_header(
            header=menu_render.header, 
            is_playing=is_playing_status,
            has_wifi=menu_render.has_wifi # This now accesses a valid attribute
        )

    # def update_now_playing_view(self, now_playing):
    #     frame = self.app_instance.frames[NowPlayingFrame]
    #     frame.update_now_playing(now_playing)

    def render_now_playing_view(self, now_playing_render):
        self.app_instance.show_frame(NowPlayingFrame)
        
        now_playing_render.subscribe(
            self.app_instance, 
            self.update_now_playing_view,
            self.get_current_playback_data_for_view
        )

    def render(self, render_object):
        """Main rendering orchestrator: switches Tkinter frames."""
        if isinstance(self.current_page, SearchPage):
            self.app_instance.show_frame(SearchFrame) 
            self.update_search_view(render_object.query, render_object.active_char, render_object.loading, render_object.results)        
        
        elif isinstance(self.current_page, NowPlayingPage):
            self.app_instance.show_frame(NowPlayingFrame) 
            self.render_now_playing_view(render_object)            
            self.app_instance.after_cancel(render_object.after_id)             

            render_object.subscribe(
                self.app_instance, 
                self.render_now_playing_view,
                self.get_current_playback_data_for_view
            )            
            logger.info("Subscribed to NowPlayingRendering updates.")
        
        elif isinstance(self.current_page, MenuPage):
             self.app_instance.show_frame(StartPage) 
             self.render_menu_view(render_object)
        
        else:
             logger.warning(f"Unknown page type encountered: {type(self.current_page)}")

    def on_play_pressed(self):
        # 1. Get the current active page from the navigation controller
        current_page = self.current_page
        
        if current_page: # Safety check
             # 2. Check if the current page has a specific on_play_pressed method
            if hasattr(current_page, 'on_play_pressed'):
                logger.info("Routing 'Play' press to current page handler (e.g., ArtistsTopTracks).")
                # Call the specific page's handler, passing 'self' (the presenter instance)
                current_page.on_play_pressed(self) 
            else:
                logger.info("Routing 'Play' press to generic toggle playback handler.")
                # Fallback to the generic toggle logic
                self.toggle_play_playback()
        else:
            logger.warning("Current page is not set; cannot handle play press.")
        
    def on_select_pressed(self):
        if isinstance(self.current_page, SearchPage):
            query = self.current_page.live_render.query
            
            logger.info(f"Presenter initiating async search for query: {query}")
            
            def search_callback(results):
                self.handle_search_results(results)

            run_async_task(
                task_func=lambda: self.spotify_service.search(query),
                callback_func=search_callback
            )
            
            if (not self.current_page.has_sub_page): 
                logger.info(f"Cannot navigate. Page '{self.current_page.header}' has no sub-page (no data?).")
                return 
            self.current_page.live_render.loading = True
            self.render(self.current_page.render())

            return

        logger.info(f"Navigating away from {self.current_page.header} via select press.")
        
        next_page = self.current_page.nav_select()

        # Check if the selection leads to a valid next page/state
        if next_page:
            # Handle the specific case where we are navigating to the Artists Top Tracks page
            if isinstance(next_page, ArtistsTopTracks):
                logger.info(f"Handling navigation to ArtistsTopTracks page for URI: {next_page.artist_uri}")
                
                # Use the service to fetch the data
                top_tracks_data = self.artist_service.fetch_artist_top_tracks(next_page.artist_uri)

                if top_tracks_data:
                    # Update the page object instance with the data before rendering
                    next_page.update_tracks_data(top_tracks_data)
                else:
                    logger.warning("Failed to fetch top tracks data. Reverting navigation.")
                    # If data fetch fails, don't change the current page
                    return 

            elif isinstance(next_page, AlbumsTracks):
                logger.info(f"Handling navigation to AlbumsTracks page for URI: {next_page.album_uri}")
                
                # Extract the pure Spotify ID from the URI (e.g., 'spotify:album:...')
                album_id = next_page.album_uri.split(':')[-1]

                # Use the service to fetch the data (assuming self.album_service exists)
                album_tracks_data = self.albums_service.fetch_album_tracks(album_id)

                if album_tracks_data:
                    # Update the page object instance with the data before rendering
                    next_page.update_tracks_data(album_tracks_data)
                else:
                    logger.warning("Failed to fetch album tracks data. Reverting navigation.")
                    return 
            elif isinstance(next_page, PlaylistTracks):
                logger.info(f"Handling navigation to PlaylistTracks page for URI: {next_page.playlist_uri}")
                
                # Extract the pure Spotify ID from the URI
                playlist_id = next_page.playlist_uri.split(':')[-1]

                # Call the simplified service method
                playlist_tracks_data_raw = self.current_users_playlist_service.fetch_current_users_playlists(playlist_id)
                logger.info(f"playlist TRACKS: {playlist_tracks_data_raw}")
                if playlist_tracks_data_raw:
                    # Update the *existing* page object instance with the raw data
                    next_page.update_tracks_data(playlist_tracks_data_raw)
                    # The presenter will continue navigating to this page automatically
                else:
                    logger.warning("Failed to fetch playlist tracks data. Reverting navigation.")
                    # If data fetching fails, stop the navigation flow
                    return 
                
            elif isinstance(next_page, SingleShow):
                logger.info(f"Handling navigation to Show tracks page for URI: {next_page.show_uri}")
                
                # Extract the pure Spotify ID from the URI
                show_id = next_page.show_uri.split(':')[-1]

                # Call the simplified service method
                show_tracks_data_raw = self.current_users_shows_service.fetch_current_users_shows(show_id)
                logger.info(f"Show TRACKS: {show_tracks_data_raw}")
                if show_tracks_data_raw:
                    # Update the *existing* page object instance with the raw data
                    next_page.update_tracks_data(show_tracks_data_raw)
                    # The presenter will continue navigating to this page automatically
                else:
                    logger.warning("Failed to fetch shows tracks data. Reverting navigation.")
                    # If data fetching fails, stop the navigation flow
                    return 
                
            # If we successfully determined the next page (and possibly updated its data)
            # Unsubscribe the previous page's rendering (if necessary)
            if self.current_page.render() and hasattr(self.current_page.render(), 'unsubscribe'):
                 self.current_page.render().unsubscribe()

            self.current_page = next_page
            logger.info(f"Successfully navigated to: {self.current_page.header}. Triggering view update.")
            self.render(self.current_page.render())
            
        else:
            # If nav_select returned None, it might mean the current page had no sub-page
            logger.warning("Navigation select returned None, staying on current page.")

            
    def handle_search_results(self, results):
        self.current_page.live_render.loading = False
        self.current_page.live_render.results = results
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

    def load_artists_data_cache(self):
        """Loads necessary artists data into the cache asynchronously on startup."""
        logger.info("Starting artists data cache load...")

        #self.playback_service.fetch_and_cache_current_state()
        artists_data = self.artist_service.fetch_followed_artists_and_cache()
        logger.info("Finished artist data cache load.")
        return artists_data
    
    def load_albums_data_cache(self):
        # This should call your Spotify client/cache to get the RAW dictionary data
        raw_data = self.albums_service.fetch_followed_albums_and_cache()
        
        if raw_data:
            # Validate the raw dictionary response from the API
            validated_model = SavedAlbums.model_validate(raw_data) 
            return validated_model
        return None
    
    def load_playlist_data_cache(self):
        # This should call your Spotify client/cache to get the RAW dictionary data
        raw_data = self.current_users_playlist_service.fetch_current_users_playlists_and_cache()
        
        if raw_data:
            # Validate the raw dictionary response from the API
            validated_model = CurrentUsersPlaylists.model_validate(raw_data) 
            return validated_model
        return None
    
    def load_shows_data_cache(self):
        # This should call your Spotify client/cache to get the RAW dictionary data
        raw_data = self.current_users_shows_service.fetch_current_users_shows_and_cache()
        
        if raw_data:
            # Validate the raw dictionary response from the API
            validated_model = UserSavedShows.model_validate(raw_data) 
            return validated_model
        return None
    
    def periodic_now_playing_update(self):
        """Fetches and updates the 'now playing' information."""
        logger.info("Running periodic now playing update.")        
        self.app_instance.after(15000, self.periodic_now_playing_update)    
    
    def get_playlist(self, id):
        try:
            results = SPOTIFY_SERVICE.playlist(id)
        except Exception as e:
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

    def toggle_play_playback(self):
        """Toggles the current playback state via the Model/Spotify Client."""
        logger.info("Toggling Playback State.")
        logger.debug(f"Active device id:{DATASTORE.get_active_device_from_cache()}")
        
        current_playback_state = SPOTIFY_SERVICE.current_playback()
        logger.info((f"CURRENT: {current_playback_state}"))
        if current_playback_state:
            if self.playback_state is None:
                logger.warning("Playback state is not available; cannot toggle playback.")
                return    
            if self.playback_state.is_playing:
                logger.info("Playback is active, attempting to pause.")
                SPOTIFY_SERVICE.pause_playback(self.playback_state.device)
                self.toggle_playback_state()
            else:
                logger.info("Playback is paused, attempting to play/resume.")
                SPOTIFY_SERVICE.start_playback(device_id=self.playback_state.device,
                                               context_uri=None,
                                               uris=[self.playback_state.item.uri],
                                               offset=None,
                                               position_ms=self.playback_state.progress_ms) 
                self.toggle_playback_state()
        else:
            logger.warning("Could not determine playback state. Cannot toggle.")

    # def on_play_pressed(self):
    #     """Handle the physical 'Play' button press from the View."""
    #     logger.debug("Physical Play button pressed.")        
    #     self.toggle_play_playback() 
    
    def periodic_update_devices(self):
        logger.info("Running periodic devices update.")
        self.get_update_devices()        
        self.app_instance.after(15000, self.periodic_update_devices)
    
    def get_update_devices(self): 
        response = SPOTIFY_SERVICE.devices()
        for index, device in enumerate(response['devices']):
            logger.info(f"Caching Device Name: {device['name']}")
            device_object = UserDevice(
                device['id'], device['is_active'], device['is_private_session'],
                device['is_restricted'], device['name'], device['type'],
                device['volume_percent'], device['supports_volume']
            )
            DATASTORE.set_user_device(device_object)       

    def update_now_playing_view(self, now_playing_data_object):
        """
        Receives the playback state object via the Rendering callback loop 
        and pushes it to the specific Tkinter frame view methods.
        """
        frame = self.app_instance.frames.get(NowPlayingFrame)
        if frame is None:
            return

        frame.update_now_playing(now_playing_data_object)
        frame.display_playback_state(now_playing_data_object)

    def setup_now_playing_updates(self):
        
        def fetch_cached_state():
            """Returns the last known good state cached in the presenter."""
            return self.playback_state

        self.now_playing_renderer.subscribe(
            app=self.app_instance, 
            callback=self.update_now_playing_view, 
            fetch_method=fetch_cached_state 
        )
    
    def get_current_playback_data_for_view(self):
        """Returns the last known good state cached in the presenter."""
        return self.playback_state

    def update_playback_info(self):
        """Coordinates getting data from the datastore/model and updating the view."""

        data_source = None
        # logger.info(f"PLAYBACK: {self.playback_state}") # Optional: keep or remove debug log

        if self.playback_state:
            # Removed the manual 'self.playback_state.progress_ms += 1000' line
            playback_state_data = self.playback_state
            data_source = "Cache"
            
        else:
            # If self.playback_state is None, read from Redis datastore
            raw_data = self.datastore.get_playback_state() 
            
            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode('utf-8')
            
            if not raw_data:
                # Handle case where Redis has no data (expired or never set)
                # You may want to call a view reset function here if you have one
                # self._view.reset_now_playing_view() 
                logger.info("No playback data in datastore.")
                # Reschedule the next update before returning
                if self.app_instance:
                    self.app_instance.after(1000, self.update_playback_info)
                return

            try:
                playback_state_data: GetPlaybackState = GetPlaybackState.model_validate_json(raw_data)
                self.playback_state = playback_state_data
                data_source = "Datastore"

            except Exception as e:
                logger.error(f"Failed to parse playback state data from datastore: {e}")
                # This also causes the function to return early, keeping self.playback_state as None
                return
        if self._view:
            # 1. Call the universal header update for the play/pause indicator
            if playback_state_data:
                self.update_current_page_header_indicator(playback_state_data.is_playing)

            # 2. Only call the specific playback display methods if the current view supports them
            if isinstance(self._view, NowPlayingFrame): # Check the type of the current view
                self._view.display_playback_state(playback_state_data)
                self.update_now_playing_view(playback_state_data)
            else:
                # Log a message if the current page doesn't use these specific display methods
                logger.debug(f"Current view ({type(self._view).__name__}) is not NowPlayingFrame; skipping full display_playback_state update.")


        # CRITICAL ADDITION: Clear the local object so the next call reads from Redis
        self.playback_state = None 

        if self.app_instance:
            self.app_instance.after(1000, self.update_playback_info)
        else:
            logger.warning("Warning: app_instance not set, cannot reschedule playback update.")

    def toggle_play_playback(self):
        # 1. Check if the local state is None. If so, try to fetch the most recent data from Redis.
        if self.playback_state is None:
            raw_data = self.datastore.get_playback_state()
            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode('utf-8')
            
            if raw_data:
                try:
                    self.playback_state = GetPlaybackState.model_validate_json(raw_data)
                except Exception as e:
                    logger.error(f"Failed to parse playback state from datastore during toggle attempt: {e}")
                    return
            else:
                logger.warning("No playback state data found in datastore; cannot toggle playback.")
                return

        # 2. Now that we guarantee self.playback_state is not None, proceed with toggling:
        if self.playback_state.is_playing:
            logger.info("Pausing playback.")
            
            # Use the correct service/client object to pause playback via Spotify API
            # Assuming you have a reference to the spotify client/service here (e.g., self.spotify_client or self.sp)
            self.spotify_service.sp.pause_playback() # <-- Use the correct object/method

            # Update the local state optimistically
            self.playback_state.is_playing = False 
        else:
            logger.info("Starting/resuming playback.")
            
            # Use the correct service/client object to start/resume playback via Spotify API
            self.spotify_service.sp.start_playback() # <-- Use the correct object/method

            # Update the local state optimistically
            self.playback_state.is_playing = True

        # Force a refresh of the UI immediately after the action
        self.update_playback_info()

    def play_track(self, track_uri: str):
        """Instructs Spotify to start playback of a specific track URI."""
        try:
            # Use the correct service/client object
            self.spotify_service.sp.start_playback(uris=[track_uri])
            logger.info(f"Playback started for URI: {track_uri}")
            
            # Immediately trigger an update after starting playback
            self.update_playback_info() 

        except Exception as e:
            logger.error(f"Failed to start playback for URI {track_uri}: {e}")

    def show_now_playing_page(self):
        """Switches the UI view to the main Now Playing Frame."""
        
        # This implementation depends heavily on how your main Tkinter app manages frames.
        # Assuming your main app object (self.app_instance) has a method to switch frames:
        if self.app_instance and hasattr(self.app_instance, 'show_frame'):
            self.app_instance.show_frame(NowPlayingFrame) # Use the actual frame name/class reference
        else:
            logger.warning("Cannot switch to Now Playing page; UI management method missing.")

    def set_active_view(self, frame_instance):
        """Called by the View's show_frame to update the Presenter's active view reference."""
        self._view = frame_instance
        # If you use a different variable name for tracking, update it here too.
        # e.g., self.current_page_instance = frame_instance

    def update_current_page_header_indicator(self, is_playing_status: bool):
        """Finds the current page/frame and updates its play/pause header indicator."""
        
        current_frame = self._view 
        # You need the actual connection status here
        is_connected = True # Replace with your actual network status check

        if current_frame and hasattr(current_frame, 'set_header'):
            # Pass the actual connection status
            current_frame.set_header(
                header=None, 
                is_playing=is_playing_status, 
                has_wifi=is_connected # <-- Use the actual variable
            )
        else:
            logger.debug(f"Current frame ({type(current_frame).__name__}) does not have a set_header method, or frame is unavailable.")


