import logging
import subprocess
import os

from Model.domain_objects import Artists, CurrentUsersPlaylists, Cursors, PlaylistItems, PlaylistTracks, SavedAlbums, ShowEpisodes, TopTracksResponse, UserSavedShows
logger = logging.getLogger(__name__)

from Constants.constants import MENU_PAGE_SIZE,LINE_NORMAL,LINE_HIGHLIGHT,NOW_PLAYING_RENDER,MENU_RENDER_TYPE,SEARCH_RENDER
import re as re
from functools import lru_cache 
from Model.app_state import SPOTIFY_SERVICE, DATASTORE 
from Presenter.view_interface import IAlbums, IArtists, IPlaylist, IShows
import time
import subprocess
import re

class LineItem():
    def __init__(self, title = "", line_type = LINE_NORMAL, show_arrow = False):
        self.title = title
        self.line_type = line_type
        self.show_arrow = show_arrow 
        
class Rendering():
    def __init__(self, type):
        self.type = type

    def unsubscribe(self):
        pass

class NowPlayingCommand():
    def __init__(self, runnable = lambda:()):
        self.has_run = False
        self.runnable = runnable
    
    def run(self):
        self.has_run = True
        self.runnable()
    
class NowPlayingRendering(Rendering):
    def __init__(self):
        super().__init__(NOW_PLAYING_RENDER)
        self.callback = None
        self.data_fetch_method = None # Add a new attribute for fetching data
        self.after_id = None

    def subscribe(self, app, callback, fetch_method):
        # Pass the method that fetches the data during subscription
        if callback == self.callback:
            return
        new_callback = self.callback is None
        self.callback = callback
        self.app = app
        self.data_fetch_method = fetch_method # Store the data retrieval method
        if new_callback:
            self.refresh()

    def refresh(self):
        if not self.callback or not self.data_fetch_method:
            return
        if self.after_id:
            self.app.after_cancel(self.after_id)
        
        # *** Call the fetch method to get the data object ***
        # *** The Presenter will provide this method ***
        data_object = self.data_fetch_method() 
        
        # *** Now pass the retrieved data object to the callback ***
        self.callback(data_object) 
        
        logger.debug("REFRESHING Now Rendinerg")
        self.after_id = self.app.after(1000, lambda: self.refresh())

    def unsubscribe(self):
        super().unsubscribe()
        self.callback = None
        self.app = None
               
class NowPlayingPage():
    def __init__(self, previous_page, header, command):
        self.has_sub_page = False
        self.previous_page = previous_page
        self.command = command
        self.header = header
        self.is_title = False
        self.inflated = False
        #self.bind("<Configure>", self.on_configure) 
        # This line will now work because the class is imported:
        self.live_render = NowPlayingRendering() 

    def on_configure(self, event):
        if not self.inflated:
            # Use event.width instead of self.winfo_width() for the binding
            parent_width = event.width
            if parent_width > 2:
                self.midpoint = (parent_width / 2) - 40
                # ... (rest of your progress bar creation logic) ...
                self.progress = self.progress_frame.create_rectangle(...)
                self.inflated = True
                # Unbind the event if you only want it to run once
                self.unbind("<Configure>") 
                
    def render(self):
        """Generates the data structure required by the Presenter to display the view."""
        
        # Pull the live data from the shared application state
        # current_track_info = DATASTORE.now_playing
        # logger.info(f"CURRENT TRACK: {current_track_info}")
        # if current_track_info:
        #     logger.info(f"Rendering Now Playing Page for: {current_track_info.title}")

        # else:
        #     logger.info("Rendering Now Playing Page: Nothing Playing.")
        
        # Return the object that the Presenter uses to update the Tkinter widgets
        return self.live_render

    def nav_back(self):
        # Implement standard back navigation
        return self.previous_page
    
    def nav_play(self):
        """Placeholder method requested by the Presenter. 
           The actual action is handled by the Presenter's toggle_play_playback."""
        logger.info("Nav Play in the Now Playing Page")
        pass 

class SearchRendering(Rendering):
    def __init__(self, query, active_char):
        super().__init__(SEARCH_RENDER)
        self.query = query
        self.active_char = active_char
        self.loading = False
        self.callback = None
        self.results = None

    def get_active_char(self):
        return ' ' if self.active_char == 26 else chr(self.active_char + ord('a'))

    def subscribe(self, app, callback):
        if (callback == self.callback):
            return
        new_callback = self.callback is None
        self.callback = callback
        self.app = app
        if new_callback:
            self.refresh()

    def refresh(self):
        if not self.callback:
            return
        self.callback(self.query, self.get_active_char(), self.loading, self.results)
        self.results = None

    def unsubscribe(self):
        super().unsubscribe()
        self.callback = None
        self.app = None
        
class SearchPage():
    def __init__(self, previous_page):
        self.header = "Search"
        self.has_sub_page = True
        self.previous_page = previous_page
        self.live_render = SearchRendering("", 0)
        self.is_title = False

    def nav_prev(self):
        self.live_render.query = self.live_render.query[0:-1]
        self.live_render.refresh()

    def nav_next(self):
        if len(self.live_render.query) > 15:
            return
        active_char = ' ' if self.live_render.active_char == 26 \
          else chr(self.live_render.active_char + ord('a')) 
        self.live_render.query += active_char
        self.live_render.refresh()

    def nav_play(self):
        pass

    def nav_up(self):
        self.live_render.active_char += 1
        if (self.live_render.active_char > 26):
            self.live_render.active_char = 0
        self.live_render.refresh()

    def nav_down(self):
        self.live_render.active_char -= 1
        if (self.live_render.active_char < 0):
            self.live_render.active_char = 26
        self.live_render.refresh()

    def run_search(self, query):
        self.live_render.loading = True
        self.live_render.refresh()
        self.live_render.results = SPOTIFY_SERVICE.search(query)
        self.live_render.loading = False
        self.live_render.refresh()

    def nav_select(self):
        return self

    def nav_back(self):
        return self.previous_page

    def render(self):
        return self.live_render

                        
EMPTY_LINE_ITEM = LineItem()
class MenuPage():
    def __init__(self, header, previous_page, has_sub_page, is_title = False):
        self.index = 0
        self.page_start = 0
        self.header = header
        self.has_sub_page = has_sub_page
        self.previous_page = previous_page
        self.is_title = is_title

    def total_size(self):
        return 0

    def page_at(self, index):
        return None

    def nav_prev(self):
        SPOTIFY_SERVICE.run_async(lambda: SPOTIFY_SERVICE.play_previous()) 

    def nav_next(self):
        SPOTIFY_SERVICE.run_async(lambda: SPOTIFY_SERVICE.play_next()) 

    def nav_play(self):
        SPOTIFY_SERVICE.run_async(lambda: SPOTIFY_SERVICE.toggle_play()) 
    
    def get_index_jump_up(self):
        return 1

    def get_index_jump_down(self):
        return 1

    def nav_up(self):
        jump = self.get_index_jump_up()
        if(self.index >= self.total_size() - jump):
            return
        if (self.index >= self.page_start + MENU_PAGE_SIZE - jump):
            self.page_start = self.page_start + jump
        self.index = self.index + jump

    def nav_down(self):
        jump = self.get_index_jump_down()
        if(self.index <= (jump - 1)):
            return
        if (self.index <= self.page_start + (jump - 1)):
            self.page_start = self.page_start - jump
            if (self.page_start == 1):
                self.page_start = 0
        self.index = self.index - jump

    def nav_select(self):
        return self.page_at(self.index)

    def nav_back(self):
        return self.previous_page

    def render(self):
        lines = []
        
        if not self.has_sub_page and isinstance(self, ShutdownPage):
         logger.debug(f"Rendering suppressed for action page: {self.header}")
         # Return a minimal rendering object that doesn't cause errors
         return MenuRendering(self.header, [], 0, 0)
     
        total_size = self.total_size()
        # Get the list of items to display (can be strings or page objects)
        display_items = self.get_pages() 
        logger.info(f"Rendering menu for {self.header}. Total size: {total_size}. Page start: {self.page_start}")
        
        for i in range(self.page_start, self.page_start + MENU_PAGE_SIZE):
            if (i < total_size):
                is_highlighted = (i == self.index)
                current_item = display_items[i] 
                
                line_item_title = None
                has_sub_page = False

                # Option A: Check for the dedicated 'header' attribute (for standard pages)
                if hasattr(current_item, 'header'):
                    line_item_title = current_item.header 
                    has_sub_page = current_item.has_sub_page
                
                # Option B: Check for a 'name' attribute (for Artist/Track objects)
                elif hasattr(current_item, 'name'):
                    line_item_title = current_item.name
                    # Assuming Artists/Tracks can lead to sub-pages
                    # You might need a way to determine this dynamically, but True is a safe bet for artists
                    if isinstance(self, ArtistsPage): 
                        has_sub_page = True 
                    # Or set based on an attribute in the Artist object if available
                
                # Option C: Fallback for unexpected types
                else:
                    line_item_title = str(current_item)
                    has_sub_page = False

                if line_item_title is None:
                    logger.warning(f"Menu item at index {i} has no title/name/header.")
                    line_item_title = "Untitled"

                lines.append(LineItem(
                    line_item_title, 
                    LINE_HIGHLIGHT if is_highlighted else LINE_NORMAL,
                    has_sub_page
                ))
            else:
                lines.append(EMPTY_LINE_ITEM)
        
        return MenuRendering(self.header, lines, self.page_start, total_size)

class SinglePlaylistPage(MenuPage):
    def __init__(self, playlist, previous_page):
        # Extract the UserPlaylist object from the dictionary
        playlist_obj = playlist['playlist']

        # The regex pattern is constant and can be defined once outside the method
        regex_pattern = re.compile(pattern="["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
                            "]+", flags=re.UNICODE)

        super().__init__(regex_pattern.sub(r'', playlist_obj.name), previous_page, has_sub_page=True)
        
        # Correctly set self.playlist to the UserPlaylist object
        self.playlist = playlist_obj
        # You can set self.tracks here or retrieve them on demand
        self.tracks = None

    def get_tracks(self):
        if self.tracks is None:
            self.tracks = DATASTORE.get_playlist_tracks(self.playlist.uri)
        return self.tracks

    def total_size(self):
        return self.playlist.track_count

    def page_at(self, index):
        track = self.get_tracks()[index]
        command = NowPlayingCommand(lambda: SPOTIFY_SERVICE.play_from_playlist(self.playlist.uri, track.uri, None))
        return NowPlayingPage(self, track.title, command)
            
class InMemoryPlaylistPage(SinglePlaylistPage):
    def __init__(self, playlist, tracks, previous_page):
        super().__init__(playlist, previous_page)
        self.tracks = tracks
            
class SearchResultsPage(MenuPage):
    def __init__(self, previous_page, results):
        super().__init__("Search Results", previous_page, has_sub_page=True)
        self.results = results
        tracks, albums, artists = len(results.tracks), len(results.albums), len(results.artists)
        # Add 1 to each count (if > 0) to make room for section header line items 
        self.tracks = tracks + 1 if tracks > 0 else 0
        self.artists = artists + 1 if artists > 0 else 0
        self.albums = albums + 1 if albums > 0 else 0
        self.total_count = self.tracks + self.albums + self.artists
        self.index = 1
        # indices of the section header line items
        self.header_indices = [0, self.tracks, self.artists + self.tracks]

    def total_size(self):
        return self.total_count

    def page_at(self, index):
        if self.tracks > 0 and index == 0:
            return PlaceHolderPage("TRACKS", self, has_sub_page=False, is_title=True)
        elif self.artists > 0 and index == self.header_indices[1]:
            return PlaceHolderPage("ARTISTS", self, has_sub_page=False, is_title=True)
        elif self.albums > 0 and index == self.header_indices[2]:
            return PlaceHolderPage("ALBUMS", self, has_sub_page=False, is_title=True)
        elif self.tracks > 0 and  index < self.header_indices[1]:
            track = self.results.tracks[index - 1]
            command = NowPlayingCommand(lambda: SPOTIFY_SERVICE.play_track(track.uri))
            return NowPlayingPage(self, track.title, command)
        elif self.albums > 0 and  index < self.header_indices[2]:
            artist = self.results.artists[index - (self.tracks + 1)]
            command = NowPlayingCommand(lambda: SPOTIFY_SERVICE.play_artist(artist.uri))
            return NowPlayingPage(self, artist.name, command)
        else:
            album = self.results.albums[index - (self.artists + self.tracks + 1)]
            tracks = self.results.album_track_map[album.uri]
            return InMemoryPlaylistPage(album, tracks, self)

    def get_index_jump_up(self):
        if self.index + 1 in self.header_indices:
            return 2
        return 1

    def get_index_jump_down(self):
        if self.index - 1 in self.header_indices:
            return 2
        return 1
    
class MenuRendering(Rendering):
    def __init__(self, header="", lines=[], page_start=0, total_count=0, has_wifi=False):
        super().__init__(MENU_RENDER_TYPE)
        self.lines = lines
        self.header = header
        self.page_start = page_start
        self.total_count = total_count
        self.has_wifi = has_wifi 

        #self.now_playing = DATASTORE.now_playing
        #self.has_internet = SPOTIFY_SERVICE.has_internet        

class SingleAlbumPage(MenuPage):
    def __init__(self, album_data, previous_page):
        super().__init__(album_data['album'].name, previous_page, has_sub_page=True)
        self.album_data = album_data

    def get_content(self):
        return self.album_data['tracks']

    def total_size(self):
        return self.album_data['album'].track_count

    def page_at(self, index):
        track = self.get_content()[index]
        album_uri = self.album_data['album'].uri
        command = NowPlayingCommand(lambda: SPOTIFY_SERVICE.play_from_album(album_uri, track.uri, None))
        return NowPlayingPage(self, track.title, command)

class ErrorPage(MenuPage):
    def __init__(self, message, previous_page):
        super().__init__("Error", previous_page, has_sub_page=False)
        self.message = message

    def get_content(self):
        return [self.message]  
         
class PlaceHolderPage(MenuPage):
    def __init__(self, header, previous_page, has_sub_page=True, is_title = False):
        super().__init__(header, previous_page, has_sub_page, is_title)    

class ArtistsPage(MenuPage,IArtists):
    def __init__(self, previous_page,artists_info=None):
        super().__init__("Artists", previous_page, has_sub_page=True)
        self.artists_info = artists_info 
        self.artists_info = artists_info or Artists(
            href="", limit=0, next=None, cursors=Cursors(after=None, before=None), total=0, items=[]
        )
        logger.info(f"ArtistsPage initialized with {len(self.artists_info.items)} artists.")

    def get_pages(self):
        """Returns the list of items (Artist objects) to be displayed in the menu."""
        # self.artists_info is the Pydantic 'Artists' model
        # .items is the list of individual 'Artist' objects
        return self.artists_info.items
    
    def total_size(self):
        # This will safely return 0 if the data hasn't been loaded yet
        return len(self.artists_info.items) 

    def page_at(self, index):
        artist_items_list = self.artists_info.items 
        logger.info(f"Yo! Total artists in list: {len(artist_items_list)}")
        artist = artist_items_list[index]
        return ArtistsTopTracks(self, artist.name, artist.uri)


    def fetch_user_artists(self, artists_info: Artists):
        logger.info(f"Joe Boo Say: {len(artists_info)} Artists called")
        self.artists_info = artists_info
        return self.artists_info.items 

    def update_artists_data(self, validated_artists_data: Artists):
        self.artists_info = validated_artists_data
        logger.info(f"ArtistsPage data updated with {len(self.artists_info.items)} artists.")

class ArtistsTopTracks(MenuPage):
    def __init__(self, previous_page, artist_name, artist_uri, tracks_data=None):
        # We set the header dynamically based on the artist
        super().__init__(f"{artist_name} - Top 10", previous_page, has_sub_page=False)
        self.artist_uri = artist_uri
        self.tracks_data = tracks_data
        
        logger.info(f"artis name: {artist_name}")
        logger.info(f"artist uri: {artist_uri}")   

    def total_size(self):
        if self.tracks_data:
            return len(self.tracks_data.tracks)
        return 0

    def page_at(self, index):
        if self.tracks_data and 0 <= index < self.total_size():
            selected_track = self.tracks_data.tracks[index]
            # Returns a string (the URI)
            return selected_track.uri 
        return None

    def get_pages(self):
        if self.tracks_data:
            return [track.name for track in self.tracks_data.tracks]
        return ["Loading Tracks..."]
    
    def update_tracks_data(self, tracks_response: TopTracksResponse):
         self.tracks_data = tracks_response  
    
    def nav_select(self):
        return self.page_at(self.index)
    
    def on_play_pressed(self, presenter):
        """Plays the currently selected track on this page."""
        selected_track_uri = self.page_at(self.index) # Gets the URI for the current index
        
        if selected_track_uri and presenter:
            logger.info(f"Attempting to play track: {selected_track_uri}")
            # Call the presenter's method to start playback
            # Assuming the presenter has a method like play_track(uri)
            presenter.play_track(selected_track_uri)
            presenter.show_now_playing_page()

        else:
            logger.warning("Could not determine selected track URI or presenter not available.")

    
class AlbumsPage(MenuPage,IAlbums):
    def __init__(self, previous_page,albums_info=None):
        super().__init__("Albums", previous_page, has_sub_page=True)
        self.albums_info = albums_info or SavedAlbums(
            href="",
            limit=0,
            # Add the missing 'offset' field required by Pydantic
            offset=0,
            next=None,
            # Remove the 'cursors' field (it's for a different API endpoint/schema)
            # cursors=Cursors(after=None, before=None),
            total=0,
            items=[]
        )
          
    def total_size(self):
        # This will safely return 0 if the data hasn't been loaded yet
        return len(self.albums_info.items) 

    def page_at(self, index):
        albums_items_list = self.albums_info.items 
        logger.info(f"Yo! Total albums in list: {len(albums_items_list)}")
        
        # 1. Get the specific SavedAlbumObject instance at the index
        saved_album_object = albums_items_list[index]
        
        # A SavedAlbumObject has an 'album' attribute which is an 'Album' object
        album_data = saved_album_object.album 
        
        # 2. Pass the correct album details to the sub-page
        # AlbumsTracks currently takes artist_name and artist_uri
        # You need to pass album_name and album_uri instead, and potentially rename 
        # the parameters in AlbumsTracks' init method for clarity.

        # Assuming AlbumsTracks is flexible with parameter names for a moment:
        return AlbumsTracks(
            previous_page=self, 
            album_name=album_data.name,  
            album_uri=album_data.uri     
        )


    def fetch_user_albums(self, albums_info: SavedAlbums):
        logger.info(f"Joe Boo Say: {len(albums_info)} Artists called")
        self.albums_info = albums_info
        return self.albums_info.items 

    def update_albums_data(self, validated_albums_data: SavedAlbums):
        self.albums_info = validated_albums_data
        logger.info(f"AlbumsPage data updated with {len(self.albums_info.items)} albums.")
    
    def get_pages(self):
        """Returns the list of items (Artist objects) to be displayed in the menu."""
        # self.artists_info is the Pydantic 'Artists' model
        # .items is the list of individual 'Artist' objects
        return [item.album.name for item in self.albums_info.items]

class AlbumsTracks(MenuPage):
    # Renamed parameters for clarity
    def __init__(self, previous_page, album_name, album_uri, tracks_data=None):
        # We set the header dynamically based on the album
        super().__init__(f"{album_name} Tracks", previous_page, has_sub_page=False)
        self.album_uri = album_uri # Storing the album URI
        self.tracks_data = tracks_data
        
        logger.info(f"Album name: {album_name}")
        logger.info(f"Album URI: {album_uri}")   
        
    def total_size(self):
        if self.tracks_data:
            return len(self.tracks_data.items) # FIX: Use .items
        return 0

    def page_at(self, index):
        if self.tracks_data and 0 <= index < self.total_size():
            selected_track = self.tracks_data.items[index] # FIX: Use .items
            # Returns a string (the URI)
            return selected_track.uri 
        return None

    def get_pages(self):
        if self.tracks_data:
            return [track.name for track in self.tracks_data.items] # FIX: Use .items
        return ["Loading Tracks..."]
    
    def update_tracks_data(self, tracks_response: TopTracksResponse):
         self.tracks_data = tracks_response  
    
    def nav_select(self):
        return self.page_at(self.index)
    
    def on_play_pressed(self, presenter):
        """Plays the currently selected track on this page."""
        selected_track_uri = self.page_at(self.index) # Gets the URI for the current index
        
        if selected_track_uri and presenter:
            logger.info(f"Attempting to play track: {selected_track_uri}")
            # Call the presenter's method to start playback
            # Assuming the presenter has a method like play_track(uri)
            presenter.play_track(selected_track_uri)
            presenter.show_now_playing_page()

        else:
            logger.warning("Could not determine selected track URI or presenter not available.")
    
        
class SettingsDetailMenu(MenuPage):
    def __init__(self, previous_page, setting_name, items, parent_settings_page=None):
        super().__init__(f"{setting_name} Details", previous_page, has_sub_page=False)
        self.items = items or []
        self.parent_settings_page = parent_settings_page 
        logger.info(f"Details menu for {setting_name} initialized.")

    def total_size(self):
        return len(self.items)

    def page_at(self, index):
        return self.items[index]

    def get_pages(self):
        return self.items

    def nav_select(self):
        selected_item = self.page_at(self.index)
        logger.info(f"Selected item: {selected_item}")

        if selected_item in self.parent_settings_page.discovered_devices:
            mac_address = self.parent_settings_page.discovered_devices[selected_item]
            logger.info(f"Attempting to connect to MAC: {mac_address}")
            
            result_message = self.parent_settings_page.run_bluetoothctl_command(
                ['connect', mac_address]
            )
            logger.info(f"Connection attempt result: {result_message}")
            
            # Returning None prevents the Presenter from attempting to navigate
            # to a new page object that doesn't exist, which fixes both errors.
            return None 

        elif selected_item in ["Pair New Device", "Turn Bluetooth On/Off", "Connect to Network", "Scan for Networks", "Wi-Fi Status", "Software Update", "About Device"]:
            logger.info(f"Handling static action: {selected_item}")
            return None 

        elif selected_item == "No Bluetooth devices found/paired." or selected_item.startswith("Error:"):
            logger.info("Nothing to select/action for this informational message.")
            return None

        else:
            return None

# The main Settings Page
class SettingsPage(MenuPage):
    def __init__(self, previous_page, settings_info=None):
        super().__init__("Settings", previous_page, has_sub_page=True)
        
        self.settings_items = [
            {"name": "Wi-Fi Settings", "type": "wifi"},
            {"name": "Bluetooth Settings", "type": "bluetooth"},
            {"name": "Other Settings", "type": "other"},
        ]
        
        # ... (rest of __init__ is the same)
        self.discovered_devices = {} 
        logger.info(f"Settings initialized with {len(self.settings_items)} static items.")

    # --- Methods required by MenuPage for rendering ---
    def get_pages(self):
        """Returns the list of names to display in the main settings menu."""
        return [item["name"] for item in self.settings_items]
    
    def total_size(self):
        """Returns the total number of items in the main settings menu."""
        return len(self.settings_items) 
    # --- End required methods ---

    def run_bluetoothctl_command(self, command_args):
        # ... (implementation from previous response)
        try:
            full_command = ['bluetoothctl'] + command_args
            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                check=True,
                encoding='utf-8',
                timeout=10 # Added timeout for safety
            )
            logger.info(f"Command '{' '.join(full_command)}' succeeded.")
            return result.stdout.strip()
        except FileNotFoundError:
            logger.error("The 'bluetoothctl' command was not found. Is BlueZ installed?")
            return f"Error: 'bluetoothctl' not found."
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {e.stderr}")
            return f"Error: {e.stderr.strip()}"
        except subprocess.TimeoutExpired:
            logger.error(f"Command timed out.")
            return f"Error: Command timed out."
        except Exception as e:
            logger.error(f"An unexpected error occurred: {e}")
            return f"Error: {e}"

    def run_bluetoothctl_devices(self):
        # ... (implementation from previous response)
        self.discovered_devices.clear() 
        try:
            result = subprocess.run(
                ['bluetoothctl', 'devices'],
                capture_output=True,
                text=True,
                check=True,
                encoding='utf-8'
            )
            output = result.stdout.strip()
            
            devices_list = []
            for line in output.split('\n'):
                match = re.match(r"Device ([\w:]+) (.*)", line)
                if match:
                    mac_address = match.group(1)
                    device_name = match.group(2)
                    display_name = f"{device_name} ({mac_address})"
                    devices_list.append(display_name)
                    self.discovered_devices[display_name] = mac_address
            
            if not devices_list:
                return ["No Bluetooth devices found/paired."]
            
            return devices_list

        except Exception as e:
            logger.error(f"Error in run_bluetoothctl_devices: {e}")
            return [f"Error listing devices: {e}"]

    def page_at(self, index):
        selected_setting = self.settings_items[index]
        setting_type = selected_setting["type"]
        setting_name = selected_setting["name"]

        logger.info(f"Navigating to {setting_name}")

        if setting_type == "wifi":
            wifi_options = ["Connect to Network", "Scan for Networks", "Wi-Fi Status"]
            return SettingsDetailMenu(self, setting_name, wifi_options, parent_settings_page=self)
        
        elif setting_type == "bluetooth":
            bt_devices = self.run_bluetoothctl_devices()
            bt_options = ["Pair New Device", "Turn Bluetooth On/Off"] + ["--- Devices ---"] + bt_devices
            return SettingsDetailMenu(self, setting_name, bt_options, parent_settings_page=self)
        
        elif setting_type == "other":
            other_options = ["Software Update", "About Device"]
            return SettingsDetailMenu(self, setting_name, other_options, parent_settings_page=self)

        else:
            # If the base MenuPage defines a default page_at, call it. 
            # Otherwise return self or a specific error page instance.
            return self 

class PlaylistsPage(MenuPage,IPlaylist):
    def __init__(self, previous_page,playlists_info=None):
        super().__init__("Playlists", previous_page, has_sub_page=True)
        self.playlists_info = playlists_info or CurrentUsersPlaylists(
            href="",
            limit=0,
            offset=0,
            next=None,
            total=0,
            items=[],
            previous=None
        )
          
    def total_size(self):
        return len(self.playlists_info.items) 

    def page_at(self, index):
        playlist_items_list = self.playlists_info.items 
        logger.info(f"Yo! Total albums in list: {len(playlist_items_list)}")
        
        saved_playlist_object = playlist_items_list[index]
        
        #playlist_data = saved_playlist_object.playlist
        
        saved_playlist_object = playlist_items_list[index]
        return PlaylistTracks(
            previous_page=self, 
            playlist_name=saved_playlist_object.name,
            playlist_uri=saved_playlist_object.uri
        )

    def fetch_user_playlist(self, playlist_info: CurrentUsersPlaylists):
        logger.info(f"Joe Boo Say: {len(playlist_info)} Playlist called")
        self.playlists_info = playlist_info # Change from self.playlist_info to self.playlists_info
        return self.playlists_info.items # Access playlists_info
    
    def update_playlist_data(self, validated_playlist_data: CurrentUsersPlaylists):
        self.playlists_info = validated_playlist_data # Change from self.playlist_info to self.playlists_info
        logger.info(f"PlaylistPage data updated with {len(self.playlists_info.items)} playlists.")
    
    def get_pages(self):
        """Returns the list of items (Artist objects) to be displayed in the menu."""
        # Access playlists_info
        return [item.name for item in self.playlists_info.items]

class PlaylistTracks(MenuPage):
    # Renamed parameters for clarity
    def __init__(self, previous_page, playlist_name, playlist_uri, tracks_data=None):
        # We set the header dynamically based on the album
        super().__init__(f"{playlist_name} Tracks", previous_page, has_sub_page=False)
        self.playlist_uri = playlist_uri # Storing the album URI
        self.tracks_data = tracks_data
        
        logger.info(f"Playlist name: {playlist_name}")
        logger.info(f"Playlist URI: {playlist_uri}")   
        
    def total_size(self):
        if self.tracks_data:
            return len(self.tracks_data.items) # FIX: Use .items
        return 0

    def page_at(self, index):
        if self.tracks_data and 0 <= index < self.total_size():
            selected_track_item = self.tracks_data.items[index] 
            
            # The URI is on the nested 'track' object:
            # return selected_track.uri # Original incorrect line
            return selected_track_item.track.uri # Corrected line

        return None

    def get_pages(self):
        if self.tracks_data:
            return [item.track.name for item in self.tracks_data.items]
        return ["Loading Tracks..."]
    
    def update_tracks_data(self, tracks_response: PlaylistTracks):
         self.tracks_data = tracks_response  
    
    def nav_select(self):
        return self.page_at(self.index)
    
    def on_play_pressed(self, presenter):
        """Plays the currently selected track on this page."""
        selected_track_uri = self.page_at(self.index) # Gets the URI for the current index
        
        if selected_track_uri and presenter:
            logger.info(f"Attempting to play track: {selected_track_uri}")
            # Call the presenter's method to start playback
            # Assuming the presenter has a method like play_track(uri)
            presenter.play_track(selected_track_uri)
            presenter.show_now_playing_page()

        else:
            logger.warning("Could not determine selected track URI or presenter not available.")

class ShowsPage(MenuPage,IShows):
    def __init__(self, previous_page,shows_info=None):
        super().__init__("Podcasts", previous_page, has_sub_page=True)
        self.shows_info = shows_info or UserSavedShows(
            href="",
            limit=0,
            offset=0,
            next=None,
            total=0,
            items=[],
            previous=None
        )
          
    def total_size(self):
        return len(self.shows_info.items) 

    def page_at(self, index):
        # shows_items_list = self.shows_info.items  <-- This line might be missing or misplaced
        # logger.info(f"Yo! Total shows in list: {len(shows_items_list)}") # And this line
        
        # Access items list directly from self.shows_info
        if not self.shows_info or index >= len(self.shows_info.items):
            return None # Handle index out of bounds gracefully

        saved_shows_object = self.shows_info.items[index]
        
        # Access the name and URI through the nested 'show' object
        show_name = saved_shows_object.show.name
        show_uri = saved_shows_object.show.uri
        
        return SingleShow(
            previous_page=self, 
            show_name=show_name, 
            show_uri=show_uri
        )
        
    def fetch_user_shows(self, shows_info: UserSavedShows):
        logger.info(f"Joe Boo Say: {len(shows_info)} shows called")
        self.shows_info = shows_info # Change from self.playlist_info to self.playlists_info
        return self.shows_info.items # Access playlists_info
    
    def update_shows_data(self, validated_shows_data: ShowEpisodes):
        self.shows_info = validated_shows_data # Change from self.playlist_info to self.playlists_info
        logger.info(f"Shows Page data updated with {len(self.shows_info.items)} shows.")
    
    def get_pages(self):
        """Returns the list of items (Shows objects) to be displayed in the menu."""
        # Access playlists_info
        return [item.show.name for item in self.shows_info.items]

class SingleShow(MenuPage):
    # Renamed parameters for clarity
    def __init__(self, previous_page, show_name, show_uri, tracks_data=None):
        # We set the header dynamically based on the album
        super().__init__(f"{show_name} Tracks", previous_page, has_sub_page=False)
        self.show_uri = show_uri # Storing the album URI
        self.tracks_data = tracks_data
        
        logger.info(f"Show name: {show_name}")
        logger.info(f"Show URI: {show_uri}")   
        
    def total_size(self):
        if self.tracks_data:
            return len(self.tracks_data.items) # FIX: Use .items
        return 0

    def page_at(self, index):
        if self.tracks_data and 0 <= index < self.total_size():
            selected_episode = self.tracks_data.items[index] 
            
            # The URI is directly on the episode object:
            # return selected_track_item.track.uri # Original incorrect line
            return selected_episode.uri # Corrected line

        return None

    def get_pages(self):
        if self.tracks_data:
            # Access the name directly from the episode object:
            # return [item.track.name for item in self.tracks_data.items] # Original incorrect line
            return [item.name for item in self.tracks_data.items] # Corrected line
        return ["Loading Tracks..."]
    
    def update_tracks_data(self, tracks_response: ShowEpisodes):
         self.tracks_data = tracks_response  
    
    def nav_select(self):
        return self.page_at(self.index)
    
    def on_play_pressed(self, presenter):
        """Plays the currently selected track on this page."""
        selected_track_uri = self.page_at(self.index) # Gets the URI for the current index
        
        if selected_track_uri and presenter:
            logger.info(f"Attempting to play track: {selected_track_uri}")
            # Call the presenter's method to start playback
            # Assuming the presenter has a method like play_track(uri)
            presenter.play_track(selected_track_uri)
            presenter.show_now_playing_page()

        else:
            logger.warning("Could not determine selected track URI or presenter not available.")

class ShutdownPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("Shutdown", previous_page, has_sub_page=False)
        self.logger = logging.getLogger(self.__class__.__name__)

        # --- Dynamic Path Calculation ---
        # Get the directory of the current file (view_pages.py or wherever this class lives)
        current_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Go up one level (to the parent directory)
        parent_dir = os.path.dirname(current_dir)
        
        # Construct the full path to the shutdown script
        script_name = "trigger_shutdown_and_halt.py"
        script_path = os.path.join(parent_dir, script_name)
        # --------------------------------

        # Define the command you want to run with sudo using the full path
        self.shutdown_command = ["sudo", "python3", script_path]
        
        self.logger.info(f"Shutdown script path set to: {script_path}")


    def nav_select(self):
        """
        When selected, this option runs the external shutdown script immediately.
        """
        self.logger.info("Shutdown option selected. Executing system halt script...")
        try:
            # Execute the command using the constructed full path
            # Your external script handles the actual app shutdown and system halt
            subprocess.run(self.shutdown_command, check=True, 
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            self.logger.info("Command executed successfully (system should be halting now).")

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Shutdown command failed with return code {e.returncode}: {e.stderr}")
            self.logger.error(f"Error output: {e.stderr}")
        except FileNotFoundError:
            # This might happen if 'sudo' isn't in the PATH, or if the script path is truly wrong
            self.logger.error(f"Error: Command or script not found. Check path: {self.shutdown_command[2]}")
        
        # Return None as the application closes externally
        return None

                        
class RootPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("sPot", previous_page, has_sub_page=True)
        # Instantiate the logger object for this class
        self.logger = logging.getLogger(self.__class__.__name__) 
        
        self.pages = [
            ArtistsPage(self),
            AlbumsPage(self),
            SettingsPage(self),
            PlaylistsPage(self),
            ShowsPage(self),
            SearchPage(self),
            NowPlayingPage(self, "Now Playing", NowPlayingCommand()),
            ShutdownPage(self) 
        ]
        self.logger.info(f"Main menu created with {len(self.pages)} items.")
        for page in self.pages:
            self.logger.info(f"  - Page added: {page.header}")

        self.index = 0
        self.page_start = 0
    
    def get_pages(self):
        # if (not DATASTORE.now_playing):
        #     return self.pages[0:-1]
        return self.pages
    
    def total_size(self):
        return len(self.get_pages())

    def page_at(self, index):
        pages = self.get_pages()
        if 0 <= index < len(pages):
            selected_page = pages[index]
            self.logger.info(f"Accessing page at index {index}: {selected_page.header}")
            return selected_page
        else:
            self.logger.warning(f"Invalid page index requested: {index}")
            return None

    def nav_select(self):
        """
        Use the generic MenuPage logic: 
        Call page_at(current_index) to return the appropriate sub-page object.
        """
        # Delete all the if/elif/pass logic you had before.
        # This one line handles all navigation correctly now:
        return self.page_at(self.index)