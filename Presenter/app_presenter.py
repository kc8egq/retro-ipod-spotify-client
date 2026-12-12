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
from Model.domain_objects import CurrentUsersPlaylists, SavedAlbums, UserSavedShows,GetPlaybackState
from Model.playback_service import PlaybackService
from Model.artist_service import ArtistService
from Model.album_service import AlbumService

STARTUP_RETRY_SECONDS = 15


def describe_startup_error(exc):
    """Turns a startup exception into a short (title, detail) message for the screen."""
    parts = []
    seen = exc
    while seen is not None and len(parts) < 10:
        parts.append(f"{type(seen).__name__} {seen}".lower())
        seen = seen.__cause__ or seen.__context__
    text = " ".join(parts)

    if "not yet valid" in text or "certificate has expired" in text:
        return "Clock is wrong", "Check the date / Witty Pi clock"
    if "invalid_grant" in text or "refresh token" in text or "oautherror" in text:
        return "Spotify login expired", "Run spotify_reauth.py"
    if any(k in text for k in ("connectionerror", "max retries", "name or service", "temporary failure",
                               "timed out", "timeout", "network is unreachable", "no route")):
        return "No network", "Waiting for Wi-Fi"
    return "Can't reach Spotify", type(exc).__name__


class AppPresenter:
    def __init__(self, view: ISpotifyView, app_instance =None):
        self._view = view
        self.app_instance = app_instance
        self.is_wheel_locked = False 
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
        self.local_update_pending = False 


    def set_wheel_lock_status(self, status: bool):
        """Updates the internal status based on GPIO monitor."""
        self.is_wheel_locked = status
        # Optional: You might want to update the UI to show a locked icon

    def set_battery_status(self, reading):
        """Shows the fuel gauge reading (a BatteryReading, or None) in the menu header."""
        from power_monitor import CHARGING_RATE
        if not self.app_instance or StartPage not in getattr(self.app_instance, 'frames', {}):
            return
        page = self.app_instance.frames[StartPage]
        if reading is None:
            page.set_battery(None)
        else:
            page.set_battery(reading.percent, charging=reading.charge_rate > CHARGING_RATE)

    def process_input_event(self, data):
        """Processes input events ONLY if not locked.
           This check is also handled in main.py, but good to have here too."""
        if self.is_wheel_locked:
            logger.info(f"Ignoring input event {data} because the wheel is locked.")
            return
        # ... existing logic to handle input data ...
        pass
    
    def switch_to_search_view(self):
        from View.view import SearchFrame

    def handle_user_login_success(self):
        from View.view import StartPage
        
    def get_now_playing(self):
        from View.view import NowPlayingFrame
        
        
    def on_app_start(self, is_retry=False):
        """
        Initiates the application's starting sequence.
        This is the logical entry point for the app flow.
        is_retry: True when called again after a failed start; the error screen
        stays up until loading succeeds (no menu flash on each retry).
        """
        logger.info("Application starting: Initializing cache and first page.")
        #self.load_initial_data_cache()
        self.current_page = RootPage(None)
        if not is_retry:
            self.render(self.current_page.render())
        try:
            validated_artists_data = self.load_artists_data_cache()
            validated_albums_data = self.load_albums_data_cache()
            validated_playlist_data = self.load_playlist_data_cache()
            validated_shows_data = self.load_shows_data_cache()
        except Exception as e:
            # Network down, clock wrong or Spotify login expired: show why on screen
            # and try again later instead of crashing to a blank screen.
            title, detail = describe_startup_error(e)
            logger.error(f"Startup data load failed ({title}): {e}")
            if self.app_instance and hasattr(self.app_instance, 'show_error'):
                self.app_instance.show_error(title, f"{detail}\nRetrying in {STARTUP_RETRY_SECONDS}s")
                self.app_instance.after(STARTUP_RETRY_SECONDS * 1000, lambda: self.on_app_start(is_retry=True))
            return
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

    def onKeyPress(self,event):
        logger.info(f"Key pressed: {event.keysym} (Char: {event.char})") 

        c = event.keycode
        if (c == UP_KEY_CODE):
            logger.info("UP_KEY")
            self.on_up_pressed()
        elif (c == DOWN_KEY_CODE):
            logger.info("DOWN_KEY_CODE")
            self.on_down_pressed()
        elif (c == RIGHT_KEY_CODE):
            logger.info("RIGHT_KEY_CODE")
            self.on_select_pressed()
        elif (c == LEFT_KEY_CODE):
            logger.info("LEFT_KEY_CODE")
            self.on_back_pressed()
        elif (c == NEXT_KEY_CODE):
            logger.info("NEXT_KEY_CODE")
            self.on_next_pressed()
        elif (c == PREV_KEY_CODE):
            logger.info("PREV_KEY_CODE")
            self.on_prev_pressed()
        elif (c == PLAY_KEY_CODE):
            logger.info("PLAY_KEY_CODE")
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
        
        # 1. Ensure the correct page frame is visible
        self.app_instance.show_frame(StartPage)
        page = self.app_instance.frames[StartPage]

        if(menu_render.total_count > MENU_PAGE_SIZE):
            page.show_scroll(menu_render.page_start, menu_render.total_count)
        else:
            page.hide_scroll()

        # 4. Iterate and set the new items
        for (i, line) in enumerate(menu_render.lines):
            # This loop will now set items on a clean slate
            page.set_list_item(i, text=line.title, line_type = line.line_type, show_arrow = line.show_arrow) 
        
        # ... rest of the function ...
        is_playing_status = None 
        if self.playback_state: 
            is_playing_status = self.playback_state.is_playing
        
        # --- DEBUG LINE ---
        logger.info(f"is_playing_status being passed to set_header is -> {is_playing_status}")
        # ------------------

        page.set_header(
            header=menu_render.header, 
            is_playing=is_playing_status,
            has_wifi=menu_render.has_wifi
        )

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
        current_page = self.current_page
        
        if current_page:
            if hasattr(current_page, 'on_play_pressed'):
                logger.info("Routing 'Play' press to current page handler (e.g., ArtistsTopTracks).")
                current_page.on_play_pressed(self) 
            else:
                logger.info("Routing 'Play' press to generic toggle playback handler.")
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
        
        if next_page is None:
            logger.info("Navigation select returned None. Assuming shutdown initiated externally. Stopping presenter actions.")
            # The external script trigger_shutdown_and_halt.py is running now.
            # We exit this function immediately and stop processing further input events.
            return
        
        if next_page:
            if isinstance(next_page, ArtistsTopTracks):
                logger.info(f"Handling navigation to ArtistsTopTracks page for URI: {next_page.artist_uri}")
                
                top_tracks_data = self.artist_service.fetch_artist_top_tracks(next_page.artist_uri)

                if top_tracks_data:
                    next_page.update_tracks_data(top_tracks_data)
                else:
                    logger.warning("Failed to fetch top tracks data. Reverting navigation.")
                    return 

            elif isinstance(next_page, AlbumsTracks):
                logger.info(f"Handling navigation to AlbumsTracks page for URI: {next_page.album_uri}")
                
                album_id = next_page.album_uri.split(':')[-1]

                album_tracks_data = self.albums_service.fetch_album_tracks(album_id)

                if album_tracks_data:
                    next_page.update_tracks_data(album_tracks_data)
                else:
                    logger.warning("Failed to fetch album tracks data. Reverting navigation.")
                    return 
            elif isinstance(next_page, PlaylistTracks):
                logger.debug(f"Handling navigation to PlaylistTracks page for URI: {next_page.playlist_uri}")
                
                playlist_id = next_page.playlist_uri.split(':')[-1]

                playlist_tracks_data_raw = self.current_users_playlist_service.fetch_current_users_playlists(playlist_id)
                logger.debug(f"playlist TRACKS: {playlist_tracks_data_raw}")
                if playlist_tracks_data_raw:
                    next_page.update_tracks_data(playlist_tracks_data_raw)
                else:
                    logger.warning("Failed to fetch playlist tracks data. Reverting navigation.")
                    return 
                
            elif isinstance(next_page, SingleShow):
                logger.info(f"Handling navigation to Show tracks page for URI: {next_page.show_uri}")
                
                show_id = next_page.show_uri.split(':')[-1]

                show_tracks_data_raw = self.current_users_shows_service.fetch_current_users_shows(show_id)
                logger.debug(f"Show TRACKS: {show_tracks_data_raw}")
                if show_tracks_data_raw:
                    next_page.update_tracks_data(show_tracks_data_raw)
                else:
                    logger.warning("Failed to fetch shows tracks data. Reverting navigation.")
                    return 
                
            if self.current_page.render() and hasattr(self.current_page.render(), 'unsubscribe'):
                 self.current_page.render().unsubscribe()

            self.current_page = next_page
            logger.info(f"Successfully navigated to: {self.current_page.header}. Triggering view update.")
            self.render(self.current_page.render())
            
        else:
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

        artists_data = self.artist_service.fetch_followed_artists_and_cache()
        logger.info("Finished artist data cache load.")
        return artists_data
    
    def load_albums_data_cache(self):
        raw_data = self.albums_service.fetch_followed_albums_and_cache()
        
        if raw_data:
            validated_model = SavedAlbums.model_validate(raw_data) 
            return validated_model
        return None
    
    def load_playlist_data_cache(self):
        raw_data = self.current_users_playlist_service.fetch_current_users_playlists_and_cache()
        
        if raw_data:
            validated_model = CurrentUsersPlaylists.model_validate(raw_data) 
            return validated_model
        return None
    
    def load_shows_data_cache(self):
        raw_data = self.current_users_shows_service.fetch_current_users_shows_and_cache()
        
        if raw_data:
            validated_model = UserSavedShows.model_validate(raw_data) 
            return validated_model
        return None
    
    def periodic_now_playing_update(self):
        """Fetches and updates the 'now playing' information."""
        logger.info("Running periodic now playing update.")        
        self.app_instance.after(15000, self.periodic_now_playing_update)    

    def toggle_play_playback(self):
        """Toggles the current playback state via the Model/Spotify Client."""
        logger.info("Toggling Playback State.")
        
        # Ensure self.playback_state is loaded if needed (safety check from previous solutions)
        if self.playback_state is None:
            # Add your robust logic here to load state from datastore or exit gracefully
            logger.warning("Playback state is not available; cannot toggle playback safely.")
            return # Exit if the state is truly unknown

        # Define action_taken here
        action_taken = False

        if self.playback_state.device is None:
            logger.warning("Active device ID is not available; cannot toggle playback.")
            return

        device_id = self.playback_state.device

        # Check the *local* state to determine action
        if self.playback_state.is_playing:
            logger.info("Playback is active, attempting to pause.")
            SPOTIFY_SERVICE.sp.pause_playback(device_id)
            self.playback_state.is_playing = False # Optimistic Update
            action_taken = True
        else:
            logger.info("Playback is paused, attempting to play/resume.")
            SPOTIFY_SERVICE.sp.start_playback(
                device_id=device_id,
                context_uri=None,
                uris=[self.playback_state.item.uri] if self.playback_state.item else None,
                offset=None,
                position_ms=self.playback_state.progress_ms
            ) 
            self.playback_state.is_playing = True # Optimistic Update
            action_taken = True
        
        # This block now works because action_taken is defined
        if action_taken:
            # Set the flag to tell the 5-second timer to ignore the next few updates
            self.local_update_pending = True
            
            self.update_header_only() 

            # Schedule a controlled verification check in 2 seconds (giving Spotify time to update)
            self.app_instance.after(2000, self.verify_playback_state)
            logger.info("Scheduled playback state verification in 2 seconds.")
            
    def periodic_update_devices(self):
        logger.info("Running periodic devices update.")
        self.get_update_devices()        
        self.app_instance.after(15000, self.periodic_update_devices) 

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

        if self.playback_state:
            playback_state_data = self.playback_state
            data_source = "Cache"
            
        else:
            raw_data = self.datastore.get_playback_state() 
            
            if isinstance(raw_data, bytes):
                raw_data = raw_data.decode('utf-8')
            
            if not raw_data:
                logger.info("No playback data in datastore.")
                if self.app_instance:
                    self.app_instance.after(1000, self.update_playback_info)
                return

            try:
                playback_state_data: GetPlaybackState = GetPlaybackState.model_validate_json(raw_data)
                self.playback_state = playback_state_data
                data_source = "Datastore"

            except Exception as e:
                logger.error(f"Failed to parse playback state data from datastore: {e}")
                return
        if self._view:
            if playback_state_data:
                self.update_current_page_header_indicator(playback_state_data.is_playing)

            if isinstance(self._view, NowPlayingFrame): # Check the type of the current view
                self._view.display_playback_state(playback_state_data)
                self.update_now_playing_view(playback_state_data)
            else:
                logger.debug(f"Current view ({type(self._view).__name__}) is not NowPlayingFrame; skipping full display_playback_state update.")

        self.playback_state = None 

        if self.app_instance:
            self.app_instance.after(1000, self.update_playback_info)
        else:
            logger.warning("Warning: app_instance not set, cannot reschedule playback update.")

    def toggle_play_playback(self):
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
  
        if self.playback_state.is_playing:
            logger.info("Pausing playback.")
            
            self.spotify_service.sp.pause_playback() 

            self.playback_state.is_playing = False 
        else:
            logger.info("Starting/resuming playback.")
            

            self.spotify_service.sp.start_playback()

            self.playback_state.is_playing = True

        self.update_playback_info()

    def play_track(self, track_uri: str):
        """Instructs Spotify to start playback of a specific track URI."""
        try:
            self.spotify_service.sp.start_playback(uris=[track_uri])
            logger.info(f"Playback started for URI: {track_uri}")
            
            self.update_playback_info() 

        except Exception as e:
            logger.error(f"Failed to start playback for URI {track_uri}: {e}")

    def show_now_playing_page(self):
        """Switches the UI view to the main Now Playing Frame."""
        
        if self.app_instance and hasattr(self.app_instance, 'show_frame'):
            self.app_instance.show_frame(NowPlayingFrame)
        else:
            logger.warning("Cannot switch to Now Playing page; UI management method missing.")

    def set_active_view(self, frame_instance):
        """Called by the View's show_frame to update the Presenter's active view reference."""
        self._view = frame_instance

    def update_current_page_header_indicator(self, is_playing_status: bool):
        """Finds the current page/frame and updates its play/pause header indicator."""
        
        current_frame = self._view 

        is_connected = True 

        if current_frame and hasattr(current_frame, 'set_header'):
            current_frame.set_header(
                header=None, 
                is_playing=is_playing_status, 
                has_wifi=is_connected 
            )
        else:
            logger.debug(f"Current frame ({type(current_frame).__name__}) does not have a set_header method, or frame is unavailable.")


    def verify_playback_state(self):
        """Fetches the actual state from Spotify after a short delay and clears the flag."""
        logger.info("Verifying playback state from Spotify server...")
        
        self.playback_service.fetch_and_cache_current_state() 
        self.update_header_only()
        logger.info("Playback state verified and UI updated.")
        
        # CRITICAL: Clear the flag after verification is complete
        self.local_update_pending = False