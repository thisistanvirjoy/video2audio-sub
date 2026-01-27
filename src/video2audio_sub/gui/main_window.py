"""Main GUI window implementation using Tkinter."""

import os
import shutil
import threading
import tempfile
from pathlib import Path
from tkinter import (
    Tk, Frame, Label, Text, Button, Entry, StringVar, OptionMenu,
    Scrollbar, ttk, messagebox, DISABLED, NORMAL, END, BooleanVar, Checkbutton
)
from typing import Optional, List, Dict, Any

from ..downloader.youtube_downloader import (
    extract_video_info,
    download_audio,
    download_subtitle,
    expand_playlist,
    is_playlist_url,
)
from ..processor.subtitle_validator import validate_subtitle_file, flag_low_quality, parse_subtitle
from ..utils.language_detector import (
    detect_subtitle_file_language,
    get_language_name,
)
from ..segmenter.segmenter import segment_audio_subtitle
from ..segmenter.segmenter import segment_audio_vad_asr
from ..utils.file_utils import (
    create_output_structure,
    generate_metadata_csv,
    extract_video_id,
)
from ..utils.constants import DEFAULT_SEGMENT_LENGTH, DEFAULT_SAMPLE_RATE


class MainWindow:
    """Main application window."""
    
    def __init__(self, root: Tk):
        self.root = root
        self.root.title("YouTube Audio-Subtitle Extractor")
        self.root.geometry("800x700")
        
        self.processing_thread: Optional[threading.Thread] = None
        self.stop_processing = False
        
        self.temp_dir = Path(tempfile.mkdtemp(prefix="video2audio_sub_"))
        self.current_video_info: Optional[Dict[str, Any]] = None
        
        self._create_widgets()
        
    def _create_widgets(self):
        """Create and arrange GUI widgets."""
        main_frame = Frame(self.root, padx=10, pady=10)
        main_frame.pack(fill='both', expand=True)
        
        # URL input section
        url_label = Label(main_frame, text="YouTube URL(s):", font=('Arial', 10, 'bold'))
        url_label.pack(anchor='w', pady=(0, 5))
        
        self.url_text = Text(main_frame, height=4, wrap='word')
        self.url_text.pack(fill='x', pady=(0, 10))
        
        # Language selection
        lang_frame = Frame(main_frame)
        lang_frame.pack(fill='x', pady=(0, 10))
        
        lang_label = Label(lang_frame, text="Subtitle Language:", font=('Arial', 10, 'bold'))
        lang_label.pack(side='left', padx=(0, 10))
        
        self.language_var = StringVar(value="")
        self.language_menu = OptionMenu(lang_frame, self.language_var, "")
        self.language_menu.pack(side='left')
        self.available_languages: List[str] = []
        
        # Segment length input
        segment_frame = Frame(main_frame)
        segment_frame.pack(fill='x', pady=(0, 10))
        
        segment_label = Label(segment_frame, text="Segment Length (seconds):", font=('Arial', 10, 'bold'))
        segment_label.pack(side='left', padx=(0, 10))
        
        self.segment_length_var = StringVar(value=str(DEFAULT_SEGMENT_LENGTH))
        segment_entry = Entry(segment_frame, textvariable=self.segment_length_var, width=10)
        segment_entry.pack(side='left')

        # ASR settings
        asr_frame = Frame(main_frame)
        asr_frame.pack(fill='x', pady=(0, 10))

        self.use_asr_var = BooleanVar(value=True)
        use_asr_checkbox = Checkbutton(asr_frame, text="Use ASR (Whisper.cpp)", variable=self.use_asr_var)
        use_asr_checkbox.pack(side='left', padx=(0, 10))

        self.use_subtitles_var = BooleanVar(value=False)
        use_subtitles_checkbox = Checkbutton(asr_frame, text="Use subtitles if available", variable=self.use_subtitles_var)
        use_subtitles_checkbox.pack(side='left')

        model_frame = Frame(main_frame)
        model_frame.pack(fill='x', pady=(0, 10))

        model_label = Label(model_frame, text="Whisper.cpp Model Path:", font=('Arial', 10, 'bold'))
        model_label.pack(side='left', padx=(0, 10))

        self.whisper_model_var = StringVar(value="")
        model_entry = Entry(model_frame, textvariable=self.whisper_model_var, width=50)
        model_entry.pack(side='left', fill='x', expand=True)

        bin_frame = Frame(main_frame)
        bin_frame.pack(fill='x', pady=(0, 10))

        bin_label = Label(bin_frame, text="Whisper.cpp Binary:", font=('Arial', 10, 'bold'))
        bin_label.pack(side='left', padx=(0, 10))

        self.whisper_bin_var = StringVar(value="whisper")
        bin_entry = Entry(bin_frame, textvariable=self.whisper_bin_var, width=30)
        bin_entry.pack(side='left')

        threads_label = Label(bin_frame, text="Threads:", font=('Arial', 10, 'bold'))
        threads_label.pack(side='left', padx=(10, 5))

        self.whisper_threads_var = StringVar(value="4")
        threads_entry = Entry(bin_frame, textvariable=self.whisper_threads_var, width=5)
        threads_entry.pack(side='left')

        cookies_frame = Frame(main_frame)
        cookies_frame.pack(fill='x', pady=(0, 10))

        cookies_label = Label(cookies_frame, text="Cookies File (yt-dlp):", font=('Arial', 10, 'bold'))
        cookies_label.pack(side='left', padx=(0, 10))

        self.cookies_file_var = StringVar(value="")
        cookies_entry = Entry(cookies_frame, textvariable=self.cookies_file_var, width=50)
        cookies_entry.pack(side='left', fill='x', expand=True)

        impersonate_frame = Frame(main_frame)
        impersonate_frame.pack(fill='x', pady=(0, 10))

        impersonate_label = Label(impersonate_frame, text="Impersonate (yt-dlp):", font=('Arial', 10, 'bold'))
        impersonate_label.pack(side='left', padx=(0, 10))

        self.impersonate_var = StringVar(value="none")
        impersonate_menu = OptionMenu(impersonate_frame, self.impersonate_var, "none", "chrome", "firefox", "edge")
        impersonate_menu.pack(side='left', padx=(0, 10))

        js_frame = Frame(main_frame)
        js_frame.pack(fill='x', pady=(0, 10))

        js_label = Label(js_frame, text="JS Runtime (yt-dlp):", font=('Arial', 10, 'bold'))
        js_label.pack(side='left', padx=(0, 10))

        self.js_runtime_var = StringVar(value="auto")
        js_menu = OptionMenu(js_frame, self.js_runtime_var, "auto", "node", "bun", "deno")
        js_menu.pack(side='left')

        normalize_frame = Frame(main_frame)
        normalize_frame.pack(fill='x', pady=(0, 10))

        normalize_label = Label(normalize_frame, text="Normalization:", font=('Arial', 10, 'bold'))
        normalize_label.pack(side='left', padx=(0, 10))

        self.script_mode_var = StringVar(value="mixed")
        script_menu = OptionMenu(normalize_frame, self.script_mode_var, "mixed", "latin_banglish")
        script_menu.pack(side='left', padx=(0, 10))

        self.remove_fillers_var = BooleanVar(value=False)
        fillers_checkbox = Checkbutton(normalize_frame, text="Remove fillers", variable=self.remove_fillers_var)
        fillers_checkbox.pack(side='left')

        confidence_frame = Frame(main_frame)
        confidence_frame.pack(fill='x', pady=(0, 10))

        self.filter_low_confidence_var = BooleanVar(value=False)
        confidence_checkbox = Checkbutton(
            confidence_frame,
            text="Filter low confidence segments",
            variable=self.filter_low_confidence_var,
        )
        confidence_checkbox.pack(side='left')
        
        # Buttons
        button_frame = Frame(main_frame)
        button_frame.pack(fill='x', pady=(0, 10))
        
        self.process_button = Button(
            button_frame,
            text="Process",
            command=self._on_process_clicked,
            bg='#4CAF50',
            fg='white',
            font=('Arial', 11, 'bold'),
            padx=20,
            pady=5
        )
        self.process_button.pack(side='left', padx=(0, 10))
        
        self.stop_button = Button(
            button_frame,
            text="Stop",
            command=self._on_stop_clicked,
            bg='#f44336',
            fg='white',
            font=('Arial', 11, 'bold'),
            padx=20,
            pady=5,
            state=DISABLED
        )
        self.stop_button.pack(side='left')
        
        # Progress bar
        self.progress_var = StringVar(value="Ready")
        progress_label = Label(main_frame, textvariable=self.progress_var, font=('Arial', 9))
        progress_label.pack(anchor='w', pady=(0, 5))
        
        self.progress_bar = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress_bar.pack(fill='x', pady=(0, 10))
        
        # Log/Status area
        log_label = Label(main_frame, text="Status Log:", font=('Arial', 10, 'bold'))
        log_label.pack(anchor='w', pady=(0, 5))
        
        log_frame = Frame(main_frame)
        log_frame.pack(fill='both', expand=True)
        
        self.log_text = Text(log_frame, wrap='word', state=DISABLED)
        log_scrollbar = Scrollbar(log_frame, orient='vertical', command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side='left', fill='both', expand=True)
        log_scrollbar.pack(side='right', fill='y')
    
    def _log(self, message: str):
        """Add message to log area."""
        self.log_text.config(state=NORMAL)
        self.log_text.insert(END, message + '\n')
        self.log_text.see(END)
        self.log_text.config(state=DISABLED)
        self.root.update_idletasks()
    
    def _on_language_changed(self, *args):
        """Handle language selection change."""
        # Could add validation here if needed
        pass
    
    def _on_process_clicked(self):
        """Handle Process button click."""
        if self.processing_thread and self.processing_thread.is_alive():
            messagebox.showwarning("Processing", "Already processing. Please wait or click Stop.")
            return
        
        # Clear log
        self.log_text.config(state=NORMAL)
        self.log_text.delete(1.0, END)
        self.log_text.config(state=DISABLED)
        
        # Validate inputs
        urls_text = self.url_text.get(1.0, END).strip()
        if not urls_text:
            messagebox.showerror("Error", "Please enter at least one YouTube URL.")
            return
        
        urls = [url.strip() for url in urls_text.split('\n') if url.strip()]
        
        try:
            segment_length = float(self.segment_length_var.get())
            if segment_length <= 0:
                raise ValueError("Segment length must be positive")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid segment length: {e}")
            return

        # Validate ASR/subtitle settings
        use_asr = self.use_asr_var.get()
        use_subtitles = self.use_subtitles_var.get()

        if not use_asr and not use_subtitles:
            messagebox.showerror("Error", "Enable ASR and/or subtitles to process videos.")
            return

        if use_asr and not self.whisper_model_var.get().strip():
            messagebox.showerror("Error", "Whisper.cpp model path is required for ASR.")
            return
        
        # Start processing in background thread
        self.stop_processing = False
        self.process_button.config(state=DISABLED)
        self.stop_button.config(state=NORMAL)
        self.progress_bar.start()
        
        self.processing_thread = threading.Thread(
            target=self._process_urls,
            args=(urls, segment_length),
            daemon=True
        )
        self.processing_thread.start()
    
    def _on_stop_clicked(self):
        """Handle Stop button click."""
        self.stop_processing = True
        self._log("Stopping processing...")
    
    def _process_urls(self, urls: List[str], segment_length: float):
        """Process list of URLs in a background thread."""
        try:
            all_urls = []
            cookies_file = self.cookies_file_var.get().strip() or None
            impersonate = self.impersonate_var.get().strip()
            js_runtime = self.js_runtime_var.get().strip()
            if impersonate == "none":
                impersonate = None
            if js_runtime == "auto":
                js_runtime = None
            
            # Expand playlists
            for url in urls:
                if self.stop_processing:
                    break
                
                if is_playlist_url(url):
                    self._log(f"Expanding playlist: {url}")
                    playlist_urls = expand_playlist(
                        url,
                        cookies_file=cookies_file,
                        impersonate=impersonate,
                        js_runtime=js_runtime,
                    )
                    all_urls.extend(playlist_urls)
                    self._log(f"Found {len(playlist_urls)} videos in playlist")
                else:
                    all_urls.append(url)
            
            total_videos = len(all_urls)
            self._log(f"Processing {total_videos} video(s)...")
            
            # Process each video
            for idx, url in enumerate(all_urls, 1):
                if self.stop_processing:
                    self._log("Processing stopped by user.")
                    break
                
                self._log(f"\n[{idx}/{total_videos}] Processing: {url}")
                
                try:
                    self._process_single_video(url, segment_length)
                    
                    # Add small delay between videos to avoid rate limiting
                    if idx < total_videos:  # Don't delay after last video
                        import time
                        time.sleep(2)  # 2 second delay between videos
                        
                except Exception as e:
                    error_msg = str(e).lower()
                    if "no subtitles" in error_msg or "skip" in error_msg.lower():
                        # Already logged in _process_single_video
                        continue
                    self._log(f"Error processing video: {str(e)}")
                    continue
            
            if not self.stop_processing:
                self._log("\n✓ Processing completed!")
                self.root.after(0, lambda: messagebox.showinfo("Success", "Processing completed!"))
            
        except Exception as e:
            error_msg = f"Fatal error: {str(e)}"
            self._log(error_msg)
            self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
        finally:
            self.root.after(0, self._on_processing_finished)
    
    def _process_single_video(self, url: str, segment_length: float):
        """Process a single video URL."""
        # Extract video info
        self.root.after(0, lambda: self.progress_var.set("Extracting video info..."))
        cookies_file = self.cookies_file_var.get().strip() or None
        impersonate = self.impersonate_var.get().strip()
        js_runtime = self.js_runtime_var.get().strip()
        if impersonate == "none":
            impersonate = None
        if js_runtime == "auto":
            js_runtime = None

        video_info = extract_video_info(
            url,
            cookies_file=cookies_file,
            impersonate=impersonate,
            js_runtime=js_runtime,
        )
        video_id = video_info['id']
        title = video_info.get('title', 'Unknown')
        
        self._log(f"Video: {title}")
        self._log(f"Video ID: {video_id}")
        
        # Get available subtitles
        available_subtitles = video_info.get('subtitles', {})
        use_asr = self.use_asr_var.get()
        use_subtitles = self.use_subtitles_var.get()

        if available_subtitles:
            subtitle_list = []
            for lang, flags in available_subtitles.items():
                lang_name = get_language_name(lang)
                subtitle_type = "auto" if flags.get('auto', False) else "manual"
                subtitle_list.append(f"{lang_name} ({lang}) [{subtitle_type}]")
            self._log(f"Available subtitles: {', '.join(subtitle_list)}")
        else:
            self._log("No subtitles available for this video.")

        if use_subtitles and not available_subtitles and not use_asr:
            self._log("⚠ Skipping video: No subtitles available and ASR disabled.")
            return
        
        # Smart language selection
        selected_lang = self.language_var.get() if use_subtitles and available_subtitles else None
        
        if use_subtitles and available_subtitles and (not selected_lang or selected_lang not in available_subtitles):
            # Priority order for auto-generated subtitles:
            # 1. Auto-generated in common languages
            # 2. Any auto-generated
            # 3. Manual subtitles in common languages
            # 4. Any available subtitle
            
            preferred_auto_langs = ['en', 'en-US', 'en-GB', 'hi', 'bn', 'es', 'pt', 'fr', 'de', 'ja', 'ko']
            
            # First, try to find auto-generated in preferred languages
            for lang in preferred_auto_langs:
                if lang in available_subtitles and available_subtitles[lang].get('auto', False):
                    selected_lang = lang
                    break
            
            # If not found, get ANY auto-generated subtitle
            if not selected_lang or selected_lang not in available_subtitles:
                for lang, flags in available_subtitles.items():
                    if flags.get('auto', False):
                        selected_lang = lang
                        break
            
            # If still no auto-generated, try manual in preferred languages
            if not selected_lang or selected_lang not in available_subtitles:
                for lang in preferred_auto_langs:
                    if lang in available_subtitles:
                        selected_lang = lang
                        break
            
            # Last resort: use first available
            if not selected_lang or selected_lang not in available_subtitles:
                selected_lang = list(available_subtitles.keys())[0]
            
            self.root.after(0, lambda: self.language_var.set(selected_lang))

        if use_subtitles and available_subtitles and selected_lang:
            subtitle_type = "auto-generated" if available_subtitles[selected_lang].get('auto', False) else "manual"
            lang_name = get_language_name(selected_lang)
            self._log(f"Using subtitle language: {selected_lang} ({lang_name}) - {subtitle_type}")
        
        # Create output structure
        output_paths = create_output_structure(os.getcwd())
        
        # Download audio
        self.root.after(0, lambda: self.progress_var.set("Downloading audio..."))
        self._log("Downloading audio...")
        temp_audio_path = str(self.temp_dir / f"{video_id}.wav")
        download_audio(
            url,
            temp_audio_path,
            DEFAULT_SAMPLE_RATE,
            cookies_file=cookies_file,
            impersonate=impersonate,
            js_runtime=js_runtime,
        )
        self._log("Audio downloaded")
        try:
            raw_output_path = Path(output_paths["raw"]) / f"{video_id}.wav"
            shutil.copy2(temp_audio_path, raw_output_path)
        except Exception as e:
            self._log(f"Warning: Failed to save raw audio: {str(e)}")

        def cleanup_temp(subtitle_path: str = None):
            try:
                if os.path.exists(temp_audio_path):
                    os.remove(temp_audio_path)
                if subtitle_path and os.path.exists(subtitle_path):
                    os.remove(subtitle_path)
            except Exception:
                pass
        
        if use_subtitles and available_subtitles and selected_lang:
            self.root.after(0, lambda: self.progress_var.set("Downloading subtitle..."))
            self._log("Downloading subtitle...")
            temp_subtitle_path = str(self.temp_dir / f"{video_id}.srt")

            try:
                download_subtitle(
                    url,
                    selected_lang,
                    temp_subtitle_path,
                    available_subtitles,
                    cookies_file=cookies_file,
                    impersonate=impersonate,
                    js_runtime=js_runtime,
                )
                self._log("Subtitle downloaded")
            except Exception as e:
                self._log(f"⚠ Subtitles unavailable: {str(e)}")
                if not use_asr:
                    cleanup_temp(temp_subtitle_path)
                    return
                self._log("Falling back to ASR pipeline...")
                temp_subtitle_path = None

            if temp_subtitle_path:
                validation = validate_subtitle_file(temp_subtitle_path)
                if not validation['valid']:
                    raise ValueError(f"Subtitle validation failed: {', '.join(validation['errors'])}")

                subtitle_data = parse_subtitle(temp_subtitle_path)

                self._log("Detecting subtitle language...")
                lang_detection = detect_subtitle_file_language(subtitle_data)
                detected_lang = lang_detection.get('primary_language', 'unknown')
                detected_name = lang_detection.get('primary_name', 'Unknown')
                confidence = lang_detection.get('confidence', 0.0)
                is_mixed = lang_detection.get('is_mixed', False)

                if detected_lang != 'unknown':
                    lang_info = f"Detected language: {detected_name} (code: {detected_lang}, confidence: {confidence:.2%})"
                    if is_mixed:
                        lang_info += " [Code-switched/mixed content]"

                    detected_langs = lang_detection.get('languages', [])
                    if len(detected_langs) > 1:
                        other_langs = ', '.join([f"{l['name']} ({l['confidence']:.1%})" for l in detected_langs[1:3]])
                        lang_info += f" | Also detected: {other_langs}"

                    self._log(lang_info)

                    if selected_lang.split('-')[0].lower() != detected_lang.lower():
                        self._log(
                            f"Note: Requested language ({selected_lang}) differs from detected language ({detected_lang})"
                        )

                quality_warnings = flag_low_quality(subtitle_data)
                if quality_warnings:
                    self._log(f"Quality warnings: {', '.join(quality_warnings)}")

                self.root.after(0, lambda: self.progress_var.set("Segmenting audio and subtitle..."))
                self._log("Segmenting with subtitles...")
                segments_metadata = segment_audio_subtitle(
                    temp_audio_path,
                    temp_subtitle_path,
                    segment_length,
                    output_paths['base'],
                    video_id
                )

                self._log(f"Created {len(segments_metadata)} subtitle-based segments")
                generate_metadata_csv(output_paths['base'], segments_metadata)
                self._log(f"Metadata saved to {output_paths['base']}/metadata.csv")
                cleanup_temp(temp_subtitle_path)
                return

        if use_asr:
            self.root.after(0, lambda: self.progress_var.set("Segmenting with VAD + ASR..."))
            self._log("Segmenting with VAD + ASR...")

            whisper_model = self.whisper_model_var.get().strip()
            whisper_bin = self.whisper_bin_var.get().strip() or "whisper"
            try:
                whisper_threads = int(self.whisper_threads_var.get().strip())
            except ValueError:
                whisper_threads = 4

            segments_metadata = segment_audio_vad_asr(
                temp_audio_path,
                output_paths['base'],
                video_id,
                whisper_model_path=whisper_model,
                whisper_bin=whisper_bin,
                language="auto",
                threads=whisper_threads,
                vad_aggressiveness=2,
                min_speech_s=2.0,
                max_speech_s=30.0,
                remove_fillers=self.remove_fillers_var.get(),
                script_mode=self.script_mode_var.get(),
                filter_low_confidence=self.filter_low_confidence_var.get(),
            )

            self._log(f"Created {len(segments_metadata)} ASR segments")
            generate_metadata_csv(output_paths['base'], segments_metadata)
            self._log(f"Metadata saved to {output_paths['base']}/metadata.csv")
            cleanup_temp()
            return

        self._log("⚠ No processing pipeline selected.")
        cleanup_temp()
        return
    
    def _on_processing_finished(self):
        """Called when processing is finished."""
        self.progress_bar.stop()
        self.progress_var.set("Ready")
        self.process_button.config(state=NORMAL)
        self.stop_button.config(state=DISABLED)
    
    def cleanup(self):
        """Clean up temporary files on exit."""
        try:
            import shutil
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
        except:
            pass
