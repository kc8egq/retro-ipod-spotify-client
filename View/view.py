import logging
import os
import sys
import tkinter as tk
from PIL import ImageTk, Image
import time
from datetime import timedelta
from Constants.constants import MENU_PAGE_SIZE,SPOT_BLACK,LARGEFONT,SPOT_GREEN,DIVIDER_HEIGHT,SPOT_WHITE,LINE_NORMAL,LINE_HIGHLIGHT
import platform 
from Presenter.view_interface import ISpotifyView
logger = logging.getLogger(__name__)
from Model.domain_objects import GetPlaybackState 
from datetime import timedelta
import time 
PERSISTENT_APP_IMAGES = {}
     
class Marquee(tk.Canvas):
    def __init__(self, parent, text, margin=2, borderwidth=0, relief='flat', fps=24):
        tk.Canvas.__init__(self, parent, highlightthickness=0, borderwidth=borderwidth, relief=relief, background=SPOT_BLACK)
        self.fps = fps
        self.margin = margin
        self.borderwidth = borderwidth
        self.saved_text = text
        self.text = self.create_text(0, -1000, text=text, font=LARGEFONT, fill=SPOT_GREEN, anchor="w", tags=("text",))        
        (x0, y0, x1, y1) = self.bbox("text")
        self.width = (x1 - x0) + (2*margin) + (2*borderwidth)
        self.height = (y1 - y0) + (2*margin) + (2*borderwidth)
        self.configure(width=self.width, height=self.height)        
        self.reset = True
        self.pause_ctr = 100
        self.after_id = None
        self.after(0, self.redraw) 

    def stop(self):
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
            print("Marquee animation stopped.")
            
    def set_text(self, text):
        if (self.saved_text == text):
            return
        self.saved_text = text
        self.itemconfig(self.text, text=text)
        (x0, y0, x1, y1) = self.bbox("text")
        self.width = (x1 - x0) + (2*self.margin) + (2*self.borderwidth)
        self.height = (y1 - y0) + (2*self.margin) + (2*self.borderwidth)
        self.configure(width=self.width, height=self.height)
        if (self.width > self.winfo_width()):
            self.coords("text", 100, self.winfo_height()/2)
        else:
            self.coords("text", (self.winfo_width() / 2) - (self.width / 2), self.winfo_height()/2)
        self.pause_ctr = 100
        self.reset = True
        self.redraw()

    def redraw(self):
        if self.after_id:
            self.after_cancel(self.after_id)
        (x0, y0, x1, y1) = self.bbox("text")
        win_width = self.winfo_width()
        if win_width < 2:
            pass
        elif self.width < win_width:
            self.coords("text", (win_width / 2) - (self.width / 2), self.winfo_height()/2)
            return 
        elif x1 < 0 or y0 < 0 or self.reset:
            self.reset = False
            self.animating = True
            x0 = 20
            y0 = int(self.winfo_height()/2)
            self.pause_ctr = 100
            self.coords("text", x0, y0)
        elif self.pause_ctr > 0:
            self.pause_ctr = self.pause_ctr - 1
        else:
            self.move("text", -2, 0)
        self.after_id = self.after(int(1000/self.fps), self.redraw)

   
class SearchFrame(tk.Frame): 
    def __init__(self, parent, controller):  
        tk.Frame.__init__(self, parent) 
        self._update_id = None 
        self.configure(bg=SPOT_BLACK)
        self.header_label = tk.Label(self, text ="Search", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.header_label.grid(sticky='we', padx=(0, 10))
        self.grid_columnconfigure(0, weight=1)
        divider = tk.Canvas(self)
        divider.configure(bg=SPOT_GREEN, height=DIVIDER_HEIGHT, bd=0, highlightthickness=0, relief='ridge')
        divider.grid(row = 1, column = 0, sticky ="we", pady=(10, int(160 * SCALE)), padx=(10, 30))
        contentFrame = tk.Canvas(self, bg=SPOT_BLACK, highlightthickness=0, relief='ridge')
        contentFrame.grid(row = 2, column = 0, sticky ="nswe")
        self.query_label = tk.Label(contentFrame, text ="", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.letter_label= tk.Label(contentFrame, text ="a", font = LARGEFONT, background=SPOT_GREEN, foreground=SPOT_BLACK) 
        self.query_label.grid(row = 0, column = 0, sticky = "nsw", padx=(120,0))
        self.letter_label.grid(row = 0, column = 1, sticky = "nsw")
        contentFrame.grid_columnconfigure(1, weight=1)
        search_line = tk.Canvas(self)
        search_line.configure(bg=SPOT_GREEN, height=5, bd=0, highlightthickness=0, relief='ridge')
        search_line.grid(row = 3, column = 0, sticky ="we", pady=10, padx=120)
        self.loading_label = tk.Label(self, text ="", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_WHITE) 
        self.loading_label.grid(row = 4, column = 0, sticky ="we", pady=(int(100 * SCALE), 0))

    def update_search(self, query, active_char, loading):
        self.query_label.configure(text=query)
        self.letter_label.configure(text=active_char)
        loading_text = "Loading..." if loading else ""
        self.loading_label.configure(text=loading_text)

    def start_updates(self):
        # Starts the loop
        # ... logic ...
        self._update_id = self.after(1000, self.start_updates)

    def stop_updates(self):
        """Cancels any pending after() calls."""
        if self._update_id:
            self.after_cancel(self._update_id)
            self._update_id = None
                    
class NowPlayingFrame(tk.Frame,ISpotifyView): 
    def __init__(self, parent, presenter):  
        tk.Frame.__init__(self, parent) 
        self._update_id = None
        self.presenter = presenter
        self._update_id = None
        self.inflated = False
        self.active = False
        self.update_time = False
        self.configure(bg=SPOT_BLACK)
        self.header_label = tk.Label(self, text ="Now Playing", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.header_label.grid(sticky='we', padx=(0, 10))
        self.grid_columnconfigure(0, weight=1)
        divider = tk.Canvas(self)
        divider.configure(bg=SPOT_GREEN, height=DIVIDER_HEIGHT, bd=0, highlightthickness=0, relief='ridge')
        divider.grid(row = 1, column = 0, sticky ="we", pady=10, padx=(10, 30))
        contentFrame = tk.Canvas(self, bg=SPOT_BLACK, highlightthickness=0, relief='ridge')
        contentFrame.grid(row = 2, column = 0, sticky ="nswe")
        contentFrame.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.context_label = tk.Label(contentFrame, text ="", font = MED_FONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.context_label.grid(row=0, column=0,sticky ="w", padx=int(50 * SCALE))
        self.artist_label = tk.Label(contentFrame, text ="", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.artist_label.grid(row=2, column=0,sticky ="we", padx=(10, 30))
        self.album_label = tk.Label(contentFrame, text ="", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.album_label.grid(row=3, column=0,sticky ="we", padx=(10, 30))
        self.track_label = Marquee(contentFrame, text="")
        self.track_label.grid(row=1, column=0,sticky ="we", padx=(30, 50))
        self.progress_frame = tk.Canvas(contentFrame, height=int(72 * SCALE), bg=SPOT_BLACK, highlightthickness=0)
        self.progress_frame.grid(row=4, column=0,sticky ="we", pady=(int(52 * SCALE), 0), padx=(30, 50))
        self.progress_start_x = 0
        self.progress = self.progress_frame.create_rectangle(
            self.progress_start_x, 0, self.progress_start_x, int(72 * SCALE), 
            fill=SPOT_GREEN, width=0
        )
        self.frame_img = ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/prog_frame.png')))
        self.time_frame = tk.Canvas(contentFrame, bg=SPOT_BLACK, highlightthickness=0)
        self.time_frame.grid(row=5, column=0,sticky ="we", padx=0, pady=(10, 0))
        self.time_frame.grid_columnconfigure(0, weight=1)
        self.elapsed_time = tk.Label(self.time_frame, text ="00:00", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        self.elapsed_time.grid(row=0, column=0, sticky ="nw", padx = int(40 * SCALE))
        self.remaining_time = tk.Label(self.time_frame, text ="-00:00", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        self.remaining_time.grid(row=0, column=1, sticky ="ne", padx = int(60 * SCALE))
        self.cached_album = None
        self.cached_artist = None
        self.track_label = Marquee(contentFrame, text="")
        self.track_label.grid(row=1, column=0,sticky ="we", padx=(30, 50))
        self.inflated = False 
        self.progress = None
        self.create_widgets()
        self.inflated = True 
    
    def create_widgets(self):
        self.progress_width = 375

        self.progress_start_x = 0 
        self.progress = self.progress_frame.create_rectangle(
            self.progress_start_x, 
            0, 
            self.progress_start_x, 
            int(72 * SCALE), 
            fill=SPOT_GREEN, 
            width=0
        )
            
    def start_updates(self):
        self._update_id = self.after(1000, self.start_updates)

    def stop_updates(self):
        """Cancels any pending after() calls and stops child widgets."""
        if self._update_id:
            self.after_cancel(self._update_id)
            self._update_id = None
        
        if self.track_label and hasattr(self.track_label, 'stop'):
            self.track_label.stop()     
                
    def display_playback_state(self, playback_info: GetPlaybackState):
        """
        Presents the retrieved playback state data in the UI using the Pydantic model.
        This is the concrete implementation of the ISpotifyView interface.
        """
        logger.info("Displaying playback State")
        self.update_idletasks() 

        if playback_info is None or playback_info.item is None:
            logger.info("Playback info or item is None. Skipping display update.")
            self.header_label.config(text="No Track Info")
            return 
        header_text = "Yo! Now Playing"
        if playback_info and playback_info.item:
            input_type = playback_info.item.type
            logger.info(f"INPUT TYPE: {input_type}")
            if input_type == 'episode':
                logger.info("Processing episode.")
                logger.info(f"Episode name: {playback_info.item.name}.")
                header_text = "Podcast Episode"
                logger.info(f"Show name: {playback_info.item.show.name}.")

            elif input_type == 'track':
                logger.info("Processing track.")
                header_text = "Music Track"
                logger.info(f"Artist: {playback_info.item.artists[0].name }")
                
            elif input_type == 'ad':
                logger.info("Processing ad")
                header_text = "Advertisement"
            else:
                logger.error("Unknown playback type.")
        self.header_label.config(text=header_text)
        logger.info(f"Header label updated to: {header_text}")  
    
    def _reset_ui_components(self):
        """Resets all UI components in the NowPlayingFrame to an empty state."""
        self.track_label.set_text("")
        self.artist_label.configure(text="")
        self.album_label.configure(text="")
        self.elapsed_time.configure(text="00:00")
        self.remaining_time.configure(text="-00:00")
        if self.inflated and self.progress:
             self.progress_frame.coords(
                self.progress, 
                self.progress_start_x, 
                0, 
                self.progress_start_x,
                int(72 * SCALE)
            )
        self.cached_album = None
        self.cached_artist = None
          
    def update_now_playing(self, now_playing):
        logger.info(f"Update_now_playing called. self.inflated is {self.inflated}")
        logger.debug(f"Now Playing{now_playing}")

        if not self.inflated:
            pass
        
        if now_playing is None or now_playing.item is None:
                # If no data is available, reset the UI components
                self._reset_ui_components()
                return

        if hasattr(now_playing, 'error_message') and now_playing.error_message and now_playing.error_message.strip():
            self.track_label.set_text(now_playing.error_message)
            self.artist_label.configure(text="")
            self.album_label.configure(text="")
            return 

        album = None
        artist = None

        if now_playing.item:
            self.track_label.set_text(now_playing.item.name) 
        
            if hasattr(now_playing.item, 'artists') and now_playing.item.artists:
                artist = now_playing.item.artists[0].name 
                if self.cached_artist != artist:
                    truncd_artist = artist if len(artist) < 20 else artist[0:17] + "..."
                    self.artist_label.configure(text=truncd_artist) 
                    self.cached_artist = artist
            elif (now_playing.item,'show'):
                                   
                artist = now_playing.item.show.name 
                if self.cached_artist != artist:
                    truncd_artist = artist if len(artist) < 20 else artist[0:17] + "..."
                    self.artist_label.configure(text=truncd_artist) 
                    self.cached_artist = artist
            else:
                self.artist_label.configure(text="")

            if hasattr(now_playing.item, 'album') and now_playing.item.album:
                album = now_playing.item.album.name
            else:
                self.album_label.configure(text="")

        else:
            self.track_label.set_text("No Track Information Available")
            self.artist_label.configure(text="")
            self.album_label.configure(text="")

        if self.cached_album != album:
            if album:
                truncd_album = album if len(album) < 20 else album[0:17] + "..."
                self.album_label.configure(text=truncd_album) 
            else:
                self.album_label.configure(text="")

            self.cached_album = album
            
        adjusted_progress_ms = now_playing.progress_ms
        duration_ms = now_playing.item.duration_ms
        adjusted_remaining_ms = max(0, duration_ms - adjusted_progress_ms)

        if self.update_time:
            total_seconds_progress = int(adjusted_progress_ms / 1000)
            minutes, seconds = divmod(total_seconds_progress, 60)
            progress_txt = f"{minutes:02}:{seconds:02}"
            
            total_seconds_remaining = int(adjusted_remaining_ms / 1000)
            minutes_rem, seconds_rem = divmod(total_seconds_remaining, 60)
            remaining_txt = f"-{minutes_rem:02}:{seconds_rem:02}"

            self.elapsed_time.configure(text=progress_txt)
            self.remaining_time.configure(text=remaining_txt)
        self.update_time = not self.update_time

        adjusted_progress_pct = min(1.0, adjusted_progress_ms / duration_ms)

        if self.inflated:
            self.progress_frame.coords(
                self.progress, 
                self.progress_start_x, 
                0, 
                self.progress_width * adjusted_progress_pct + self.progress_start_x,
                int(72 * SCALE)
            )
class StartPage(tk.Frame): 
    def __init__(self, parent, controller):  
        tk.Frame.__init__(self, parent) 
        self._update_id = None
        self.app_images = controller.app_images 
        
        self.configure(bg=SPOT_BLACK)
        header_container = tk.Canvas(self, bg=SPOT_BLACK, highlightthickness=0, relief='ridge')
        header_container.grid(sticky='we')
        self.header_label = tk.Label(header_container, text ="sPot", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN) 
        self.header_label.grid(sticky='we', column=1, row=0, padx=(0, 10))
        
        self.play_indicator = tk.Label(header_container, image=self.app_images['space'], background=SPOT_BLACK)
        self.play_indicator.grid(sticky='w', column=0, row=0, padx=(70 * SCALE,0))
        self.wifi_indicator = tk.Label(header_container, image=self.app_images['space'], background=SPOT_BLACK)
        self.wifi_indicator.grid(sticky='w', column=2, row=0, padx=(0,90 * SCALE))
        # Battery % from the fuel gauge. It takes the Wi-Fi icon's place (the header
        # has no room for both) and stays hidden while there is no reading.
        self.battery_label = tk.Label(header_container, text="", font=("ChicagoFLF", int(40 * SCALE)), background=SPOT_BLACK, foreground=SPOT_GREEN)
        self.battery_label.grid(sticky='e', column=2, row=0, padx=(0,70 * SCALE))
        self.battery_label.grid_remove()

        header_container.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        divider = tk.Canvas(self)
        divider.configure(bg=SPOT_GREEN, height=DIVIDER_HEIGHT, bd=0, highlightthickness=0, relief='ridge')
        divider.grid(row = 1, column = 0, sticky ="we", pady=10, padx=(10, 30))
        contentFrame = tk.Canvas(self, bg=SPOT_BLACK, highlightthickness=0, relief='ridge')
        contentFrame.grid(row = 2, column = 0, sticky ="nswe")
        self.grid_rowconfigure(2, weight=1)
        listFrame = tk.Canvas(contentFrame)
        listFrame.configure(bg=SPOT_BLACK, bd=0, highlightthickness=0)
        listFrame.grid(row=0, column=0, sticky="nsew")
        contentFrame.grid_rowconfigure(0, weight=1)
        contentFrame.grid_columnconfigure(0, weight=1)

        # scrollbar 
        self.scrollFrame = tk.Canvas(contentFrame)
        self.scrollFrame.configure(bg=SPOT_BLACK, width=int(50 * SCALE), bd=0, highlightthickness=4, highlightbackground=SPOT_GREEN)
        self.scrollBar = tk.Canvas(self.scrollFrame, bg=SPOT_GREEN, highlightthickness=0, width=int(20 * SCALE))
        self.scrollBar.place(in_=self.scrollFrame, relx=.5,  y=int(10 * SCALE), anchor="n", relwidth=.6, relheight=.9)
        self.scrollFrame.grid(row=0, column=1, sticky="ns", padx=(0, 30), pady=(0, 10))
        
        self.listItems = []
        self.arrows=[]
        for x in range(6):
            item = tk.Label(listFrame, text =" " + str(x), justify=tk.LEFT, anchor="w", font = LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN, padx=(30 * SCALE))
            imgLabel = tk.Label(listFrame, image=self.app_images['arrow_grn'], background=SPOT_BLACK)
            imgLabel.image = self.app_images['arrow_grn'] 
            imgLabel.grid(row=x, column=1, sticky="nsw", padx = (0, 30))
            item.grid(row = x, column = 0, sticky="ew",padx = (10, 0))
            self.listItems.append(item)
            self.arrows.append(imgLabel)
        listFrame.grid_columnconfigure(0, weight=1)
    
    def start_updates(self):
        self._update_id = self.after(1000, self.start_updates)

    def stop_updates(self):
        """Cancels any pending after() calls."""
        if self._update_id:
            self.after_cancel(self._update_id)
            self._update_id = None

    def show_scroll(self, index, total_count):
        scroll_bar_y_rel_size = max(0.9 - (total_count - MENU_PAGE_SIZE) * 0.06, 0.03)
        scroll_bar_y_raw_size = scroll_bar_y_rel_size * self.scrollFrame.winfo_height()
        percentage = index / (total_count - 1)
        offset = ((1 - percentage) * (scroll_bar_y_raw_size + int(20 * SCALE))) - (scroll_bar_y_raw_size + int(10 * SCALE))
        self.scrollBar.place(in_=self.scrollFrame, relx=.5, rely=percentage, y=offset, anchor="n", relwidth=.66, relheight=scroll_bar_y_rel_size)
        self.scrollFrame.grid(row=0, column=1, sticky="ns", padx=(0, 30), pady=(0, 10))

    def hide_scroll(self):
        self.scrollFrame.grid_forget()

    def set_header(self, header=None, is_playing: bool = None, has_wifi: bool = False):
        if header is not None:
            truncd_header = header if len(header) < 20 else header[0:17] + "..."
            self.header_label.configure(text=truncd_header)
        play_image = self.app_images['space'] 
        if is_playing is not None:
            play_image = self.app_images['play'] if is_playing else self.app_images['pause']
        
        self.play_indicator.configure(image = play_image)
        self.play_indicator.image = play_image
        
        wifi_image = self.app_images['wifi'] if has_wifi else self.app_images['space']

        self.wifi_indicator.configure(image = wifi_image)
        self.wifi_indicator.image = wifi_image
    
    def set_battery(self, percent=None, charging=False):
        """Shows e.g. "87%" (or "+87%" while charging); None clears it."""
        if percent is None:
            if self.battery_label.winfo_ismapped() or self.battery_label.cget("text"):
                self.battery_label.configure(text="")
                self.battery_label.grid_remove()
                self.wifi_indicator.grid()
            return
        text = ("+" if charging else "") + f"{int(round(percent))}%"
        if self.battery_label.cget("text") != text:
            self.battery_label.configure(text=text)
        if not self.battery_label.winfo_ismapped():
            self.wifi_indicator.grid_remove()
            self.battery_label.grid()

    def set_list_item(self, index, text, line_type = LINE_NORMAL, show_arrow = False):
        bgColor = SPOT_GREEN if line_type == LINE_HIGHLIGHT else SPOT_BLACK
        txtColor = SPOT_BLACK if line_type == LINE_HIGHLIGHT else \
            (SPOT_GREEN if line_type == LINE_NORMAL else SPOT_WHITE)
        truncd_text = text if len(text) < 17 else text[0:15] + "..."
        self.listItems[index].configure(background=bgColor, foreground=txtColor, text=truncd_text)
        arrow = self.arrows[index]
        arrow.grid(row=index, column=1, sticky="nsw", padx = (0, 30))
        
        if not show_arrow:
            img_key = 'arrow_empty'
        elif line_type == LINE_HIGHLIGHT:
            img_key = 'arrow_blk'
        else:
            img_key = 'arrow_grn'
        
        arrowImg = PERSISTENT_APP_IMAGES[img_key]
        arrow.configure(background=bgColor, image=arrowImg)
        arrow.image = arrowImg 
        
    
def flattenAlpha(img):
    global SCALE
    [img_w, img_h] = img.size
    img = img.resize((int(img_w * SCALE), int(img_h * SCALE)), Image.Resampling.LANCZOS)
    alpha = img.split()[-1]
    ab = alpha.tobytes()
    checked = []
    transparent = 50  

    p = 0
    for pixel in range(0, len(ab)):
        if ab[pixel] < transparent:
            checked.append(0)
        else:
            checked.append(255)
        p += 1

    mask = Image.frombytes('L', img.size, bytes(checked))

    img.putalpha(mask)

    return img

class tkinterApp(tk.Tk): 
      
    def __init__(self, presenter_instance, *args, **kwargs):
        self.presenter = presenter_instance 
        tk.Tk.__init__(self, *args, **kwargs) 
        
        global SCALE
        
        self.OS_TYPE = platform.system()
        
        if (self.OS_TYPE == 'Darwin'):
            self.geometry("320x240")
            SCALE = 0.3
        else:
            self.attributes('-fullscreen', True)
            SCALE = self.winfo_screenheight() / 930
        global PERSISTENT_APP_IMAGES
        PERSISTENT_APP_IMAGES = {
            'arrow_grn': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_arrow_grn.png'))),
            'arrow_blk': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_arrow_blk.png'))),
            'arrow_empty': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_arrow_empty.png'))),
            'play': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_play.png'))),
            'pause': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_pause.png'))),
            'space': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_space.png'))),
            'wifi': ImageTk.PhotoImage(flattenAlpha(Image.open('View/images/pod_wifi.png'))),
        }
        
        # Point the instance variable to the global dictionary
        self.app_images = PERSISTENT_APP_IMAGES 
        
        self._after_id = None 
        self._is_closing = False
        
        self.protocol("WM_DELETE_WINDOW", self.on_app_close)

        # Keep the font definitions (they rely on the correct SCALE calculation above)
        global LARGEFONT, MED_FONT 
        LARGEFONT =("ChicagoFLF", int(72 * SCALE))
        MED_FONT =("ChicagoFLF", int(52 * SCALE))
        
        self.container = tk.Frame(self)  
        self.container.pack(side = "top", fill = "both", expand = True)  
        self.container.grid_rowconfigure(0, weight = 1) 
        self.container.grid_columnconfigure(0, weight = 1) 
   
        self.frames = {}  
   
        for F in (StartPage, NowPlayingFrame, SearchFrame, ShutdownFrame, ErrorFrame):
                frame = F(self.container, self) 
                self.frames[F] = frame  
                frame.grid(row = 0, column = 0, sticky ="nsew") 
   
        self.show_frame(StartPage) 
        
        self.now_playing_frame = self.frames[NowPlayingFrame]
       
    def on_app_close(self):
        """Custom handler for closing the application."""
        if self._is_closing:
            os._exit(0) 

        self._is_closing = True
        logger.info("Application shutting down...")
        
        self.show_frame(ShutdownFrame)
        self.update()

        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
            
        for frame_class in self.frames:
            frame_instance = self.frames[frame_class]
            if hasattr(frame_instance, 'stop_updates') and frame_class != ShutdownFrame:
                frame_instance.stop_updates()
                
        if hasattr(self.now_playing_frame, 'stop_updates'):
             self.now_playing_frame.stop_updates()

        try:
            self.unbind('<Key>')
        except tk.TclError:
            pass
            
        self.after(3000, self.force_exit)

    def set_shutdown_message(self, text):
        self.frames[ShutdownFrame].set_message(text)

    def show_error(self, title, detail=""):
        """Shows a full-screen error message (e.g. no network / Spotify login expired)."""
        self.frames[ErrorFrame].set_message(title, detail)
        self.show_frame(ErrorFrame)

    def force_exit(self):
        try:
            self.destroy() 
        except tk.TclError:
            logger.info("TclError caught during destroy(), forcing system exit.")
        os._exit(0)
   
    def show_frame(self, cont): 
        frame = self.frames[cont] 
        frame.tkraise()
        
        if hasattr(self.presenter, 'set_active_view'):
            self.presenter.set_active_view(frame) 
        
        if cont == NowPlayingFrame:
            if hasattr(frame, 'start_updates'):
                 frame.start_updates()
                 
    def set_presenter(self, presenter):
        self.presenter = presenter
        
    def inject_test_data(self):
        """Retrieves cached GetPlaybackState data from the presenter and calls the interface method."""
        print("Retrieving and injecting actual cached data via display_playback_state...")
        cached_state = self.presenter.get_cached_playback_state()
        
        if cached_state and cached_state.item:
            logger.info(f"Found cached track: {cached_state.item.name}")
            self.now_playing_frame.display_playback_state(cached_state) 
        else:
            logger.info("Presenter has no valid GetPlaybackState data cached yet.")
        self.show_frame(NowPlayingFrame)

class ShutdownFrame(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        self.configure(bg=SPOT_BLACK) 

        self.label = tk.Label(
            self, 
            text="Shutting down...", 
            font=LARGEFONT,
            background=SPOT_BLACK, 
            foreground=SPOT_GREEN
        )
        self.label.pack(pady=100, padx=10)

    def set_message(self, text):
        self.label.configure(text=text)

class ErrorFrame(tk.Frame):
    """Full-screen message shown when the app can't start normally (no network, clock wrong, login expired)."""
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.controller = controller
        self.configure(bg=SPOT_BLACK)
        wrap = int(1150 * SCALE)

        self.title_label = tk.Label(
            self,
            text="",
            font=LARGEFONT,
            background=SPOT_BLACK,
            foreground=SPOT_GREEN,
            wraplength=wrap,
            justify="center"
        )
        self.title_label.pack(pady=(int(140 * SCALE), int(40 * SCALE)), padx=10)

        self.detail_label = tk.Label(
            self,
            text="",
            font=MED_FONT,
            background=SPOT_BLACK,
            foreground=SPOT_GREEN,
            wraplength=wrap,
            justify="center"
        )
        self.detail_label.pack(padx=10)

    def set_message(self, title, detail=""):
        self.title_label.configure(text=title)
        self.detail_label.configure(text=detail)
