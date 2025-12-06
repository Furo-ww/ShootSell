"""
AI Jewelry Image Generator - Desktop Application
Enhanced standalone application with local AI processing
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import os
import sys
import json
from pathlib import Path
from PIL import Image, ImageTk
import cv2
import numpy as np

# Add modules to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_engine import LocalAIEngine
from core.batch_processor import BatchProcessor
from core.settings_manager import SettingsManager
from gui.components import ImagePreviewCanvas, ProcessingDialog, SettingsWindow
from utils.file_manager import FileManager
from utils.logger import Logger

class JewelryGeneratorApp:
    """Main desktop application window"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("AI Jewelry Generator Pro - Desktop")
        self.root.geometry("1400x900")
        
        # Initialize components
        self.settings_manager = SettingsManager()
        self.ai_engine = LocalAIEngine()
        self.batch_processor = BatchProcessor()
        self.file_manager = FileManager()
        self.logger = Logger()
        
        # Application state
        self.uploaded_files = []
        self.results = {}
        self.processing = False
        self.current_settings = self.settings_manager.load_settings()
        
        # Threading
        self.processing_queue = queue.Queue()
        self.result_queue = queue.Queue()
        
        # Setup UI
        self.setup_ui()
        self.setup_bindings()
        
        # Load last session
        self.load_last_session()
        
        # Start result checking
        self.check_results()
    
    def setup_ui(self):
        """Setup the main user interface"""
        # Configure root
        self.root.configure(bg='#f0f0f0')
        
        # Create main container
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left Panel - Input
        self.setup_input_panel(main_container)
        
        # Right Panel - Results
        self.setup_results_panel(main_container)
        
        # Bottom Panel - Status
        self.setup_status_panel()
        
        # Menu bar
        self.setup_menu()
    
    def setup_input_panel(self, parent):
        """Setup input panel"""
        input_frame = ttk.LabelFrame(parent, text="Input & Settings", padding=10)
        input_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        # File upload area
        upload_frame = ttk.LabelFrame(input_frame, text="Upload Images", padding=5)
        upload_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Drag & Drop Canvas
        self.upload_canvas = tk.Canvas(
            upload_frame, 
            width=400, 
            height=200, 
            bg='white',
            relief='sunken',
            borderwidth=2
        )
        self.upload_canvas.pack(pady=5)
        
        # Upload instructions
        self.upload_canvas.create_text(
            200, 100,
            text="Drag & Drop images here\nor click to browse",
            font=('Arial', 12),
            fill='gray'
        )
        
        self.upload_canvas.bind("<Button-1>", self.browse_files)
        
        # File list
        list_frame = ttk.Frame(upload_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.file_listbox = tk.Listbox(
            list_frame, 
            yscrollcommand=scrollbar.set,
            height=6
        )
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.file_listbox.yview)
        
        # Description
        desc_frame = ttk.LabelFrame(input_frame, text="Description", padding=5)
        desc_frame.pack(fill=tk.X, pady=5)
        
        self.description_text = tk.Text(
            desc_frame, 
            height=4, 
            wrap=tk.WORD
        )
        self.description_text.pack(fill=tk.X)
        
        # Style Selection
        style_frame = ttk.LabelFrame(input_frame, text="Style Presets", padding=5)
        style_frame.pack(fill=tk.X, pady=5)
        
        self.style_var = tk.StringVar(value="professional")
        styles = [
            ("Professional", "professional"),
            ("Luxury", "luxury"),
            ("Minimal", "minimal"),
            ("Artistic", "artistic"),
            ("Studio", "studio")
        ]
        
        for i, (text, value) in enumerate(styles):
            ttk.Radiobutton(
                style_frame, 
                text=text, 
                variable=self.style_var,
                value=value
            ).grid(row=i//3, column=i%3, sticky=tk.W, padx=5, pady=2)
        
        # Quality Settings
        quality_frame = ttk.LabelFrame(input_frame, text="Quality Settings", padding=5)
        quality_frame.pack(fill=tk.X, pady=5)
        
        self.quality_boost_var = tk.BooleanVar(value=True)
        self.hdr_effect_var = tk.BooleanVar(value=False)
        self.defect_removal_var = tk.BooleanVar(value=True)
        
        ttk.Checkbutton(
            quality_frame, 
            text="Quality Boost (+AI Enhancement)",
            variable=self.quality_boost_var
        ).pack(anchor=tk.W)
        
        ttk.Checkbutton(
            quality_frame, 
            text="HDR Effect",
            variable=self.hdr_effect_var
        ).pack(anchor=tk.W)
        
        ttk.Checkbutton(
            quality_frame, 
            text="Auto Defect Removal",
            variable=self.defect_removal_var
        ).pack(anchor=tk.W)
        
        # Output Settings
        output_frame = ttk.LabelFrame(input_frame, text="Output Settings", padding=5)
        output_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(output_frame, text="Output Folder:").pack(anchor=tk.W)
        
        output_path_frame = ttk.Frame(output_frame)
        output_path_frame.pack(fill=tk.X, pady=2)
        
        self.output_path_var = tk.StringVar(value=self.current_settings.get('output_folder', ''))
        self.output_path_entry = ttk.Entry(
            output_path_frame, 
            textvariable=self.output_path_var
        )
        self.output_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(
            output_path_frame, 
            text="Browse",
            command=self.browse_output_folder
        ).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Action Buttons
        button_frame = ttk.Frame(input_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(
            button_frame, 
            text="Generate Images",
            command=self.generate_images,
            style="Accent.TButton"
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(
            button_frame, 
            text="Batch Process",
            command=self.batch_process
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        ttk.Button(
            button_frame, 
            text="Settings",
            command=self.open_settings
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))
    
    def setup_results_panel(self, parent):
        """Setup results panel"""
        results_frame = ttk.LabelFrame(parent, text="Results", padding=10)
        results_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        # Create notebook for different result types
        self.results_notebook = ttk.Notebook(results_frame)
        self.results_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Cutout Images Tab
        self.cutout_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.cutout_frame, text="Cutout Images")
        
        self.cutout_canvas = ImagePreviewCanvas(self.cutout_frame)
        self.cutout_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Contextual Images Tab
        self.contextual_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.contextual_frame, text="Contextual Images")
        
        self.contextual_canvas = ImagePreviewCanvas(self.contextual_frame)
        self.contextual_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Quality Metrics Tab
        self.metrics_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.metrics_frame, text="Quality Metrics")
        
        self.setup_metrics_tab()
        
        # Export buttons
        export_frame = ttk.Frame(results_frame)
        export_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(
            export_frame, 
            text="Export Selected",
            command=self.export_selected
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(
            export_frame, 
            text="Export All",
            command=self.export_all
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            export_frame, 
            text="Open Folder",
            command=self.open_output_folder
        ).pack(side=tk.LEFT, padx=5)
    
    def setup_metrics_tab(self):
        """Setup quality metrics tab"""
        # Create treeview for metrics
        columns = ('Image', 'CLIP Score', 'Geometry', 'Realism', 'Overall')
        self.metrics_tree = ttk.Treeview(
            self.metrics_frame, 
            columns=columns, 
            show='tree headings'
        )
        
        for col in columns:
            self.metrics_tree.heading(col, text=col)
            self.metrics_tree.column(col, width=100)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(
            self.metrics_frame, 
            orient=tk.VERTICAL, 
            command=self.metrics_tree.yview
        )
        h_scrollbar = ttk.Scrollbar(
            self.metrics_frame, 
            orient=tk.HORIZONTAL, 
            command=self.metrics_tree.xview
        )
        
        self.metrics_tree.configure(
            yscrollcommand=v_scrollbar.set,
            xscrollcommand=h_scrollbar.set
        )
        
        # Grid layout
        self.metrics_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        self.metrics_frame.grid_rowconfigure(0, weight=1)
        self.metrics_frame.grid_columnconfigure(0, weight=1)
    
    def setup_status_panel(self):
        """Setup status panel"""
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 10))
        
        # Status label
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(
            status_frame, 
            textvariable=self.status_var,
            relief=tk.SUNKEN
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            status_frame, 
            variable=self.progress_var,
            length=200
        )
        self.progress_bar.pack(side=tk.RIGHT, padx=(10, 0))
    
    def setup_menu(self):
        """Setup menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Images", command=self.browse_files)
        file_menu.add_command(label="Batch Process Folder", command=self.batch_process_folder)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        edit_menu.add_command(label="Settings", command=self.open_settings)
        edit_menu.add_command(label="Clear Results", command=self.clear_results)
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Zoom In", command=lambda: self.zoom_images(1.2))
        view_menu.add_command(label="Zoom Out", command=lambda: self.zoom_images(0.8))
        view_menu.add_command(label="Reset Zoom", command=self.reset_zoom)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Guide", command=self.show_help)
        help_menu.add_command(label="About", command=self.show_about)
    
    def setup_bindings(self):
        """Setup event bindings"""
        # Keyboard shortcuts
        self.root.bind('<Control-o>', lambda e: self.browse_files())
        self.root.bind('<Control-g>', lambda e: self.generate_images())
        self.root.bind('<Control-s>', lambda e: self.open_settings())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        
        # Window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def browse_files(self):
        """Browse for image files"""
        files = filedialog.askopenfilenames(
            title="Select Jewelry Images",
            filetypes=[
                ("Image Files", "*.jpg *.jpeg *.png *.webp"),
                ("JPEG Files", "*.jpg *.jpeg"),
                ("PNG Files", "*.png"),
                ("All Files", "*.*")
            ]
        )
        
        if files:
            self.add_files(files)
    
    def add_files(self, files):
        """Add files to the list"""
        for file_path in files:
            if file_path not in self.uploaded_files:
                self.uploaded_files.append(file_path)
                self.file_listbox.insert(tk.END, os.path.basename(file_path))
        
        self.update_status(f"Added {len(files)} images")
    
    def browse_output_folder(self):
        """Browse for output folder"""
        folder = filedialog.askdirectory(
            title="Select Output Folder"
        )
        
        if folder:
            self.output_path_var.set(folder)
            self.current_settings['output_folder'] = folder
            self.settings_manager.save_settings(self.current_settings)
    
    def generate_images(self):
        """Generate images from uploaded files"""
        if not self.uploaded_files:
            messagebox.showwarning("No Files", "Please upload images first")
            return
        
        description = self.description_text.get("1.0", tk.END).strip()
        if not description:
            messagebox.showwarning("No Description", "Please provide a description")
            return
        
        # Start processing in background thread
        self.processing = True
        self.progress_var.set(0)
        self.update_status("Processing images...")
        
        processing_thread = threading.Thread(
            target=self.process_images_thread,
            args=(self.uploaded_files.copy(), description)
        )
        processing_thread.daemon = True
        processing_thread.start()
    
    def process_images_thread(self, files, description):
        """Background thread for image processing"""
        try:
            # Generate images
            results = self.ai_engine.generate_enhanced(
                image_paths=files,
                description=description,
                style_preset=self.style_var.get(),
                quality_boost=self.quality_boost_var.get(),
                hdr_effect=self.hdr_effect_var.get(),
                defect_removal=self.defect_removal_var.get()
            )
            
            # Put results in queue for main thread
            self.result_queue.put(('success', results))
            
        except Exception as e:
            self.result_queue.put(('error', str(e)))
    
    def check_results(self):
        """Check for processing results"""
        try:
            while not self.result_queue.empty():
                result_type, result = self.result_queue.get()
                
                if result_type == 'success':
                    self.display_results(result)
                    self.processing = False
                    self.progress_var.set(100)
                    self.update_status("Processing complete!")
                elif result_type == 'error':
                    messagebox.showerror("Processing Error", result)
                    self.processing = False
                    self.progress_var.set(0)
                    self.update_status("Processing failed")
        
        except queue.Empty:
            pass
        
        # Check again after 100ms
        self.root.after(100, self.check_results)
    
    def display_results(self, results):
        """Display processing results"""
        self.results = results
        
        # Display cutout images
        self.cutout_canvas.display_images(results.get('cutout_images', []))
        
        # Display contextual images
        self.contextual_canvas.display_images(results.get('contextual_images', []))
        
        # Update metrics
        self.update_metrics(results.get('quality_metrics', {}))
        
        # Save results
        self.save_results(results)
    
    def update_metrics(self, metrics):
        """Update quality metrics display"""
        # Clear existing items
        for item in self.metrics_tree.get_children():
            self.metrics_tree.delete(item)
        
        # Add new metrics
        for i, (image_name, metric_data) in enumerate(metrics.items()):
            values = (
                image_name,
                f"{metric_data.get('clip_score', 0):.3f}",
                f"{metric_data.get('geometry_score', 0):.3f}",
                f"{metric_data.get('realism_score', 0):.3f}",
                f"{metric_data.get('overall_score', 0):.3f}"
            )
            self.metrics_tree.insert('', 'end', values=values)
    
    def save_results(self, results):
        """Save results to output folder"""
        output_folder = self.output_path_var.get()
        if not output_folder:
            output_folder = os.path.expanduser("~/Desktop/JewelryResults")
            os.makedirs(output_folder, exist_ok=True)
        
        # Save all images
        self.file_manager.save_results(results, output_folder)
        self.update_status(f"Results saved to {output_folder}")
    
    def batch_process(self):
        """Process batch of images"""
        folder = filedialog.askdirectory(title="Select Folder with Images")
        if folder:
            self.batch_processor.process_folder(
                folder,
                self.description_text.get("1.0", tk.END).strip(),
                self.style_var.get(),
                self.output_path_var.get()
            )
    
    def open_settings(self):
        """Open settings window"""
        settings_window = SettingsWindow(self.root, self.current_settings)
        self.root.wait_window(settings_window)
        
        # Reload settings if changed
        self.current_settings = self.settings_manager.load_settings()
    
    def clear_results(self):
        """Clear all results"""
        self.results = {}
        self.cutout_canvas.clear()
        self.contextual_canvas.clear()
        
        # Clear metrics
        for item in self.metrics_tree.get_children():
            self.metrics_tree.delete(item)
        
        self.update_status("Results cleared")
    
    def update_status(self, message):
        """Update status bar"""
        self.status_var.set(message)
        self.root.update_idletasks()
    
    def zoom_images(self, factor):
        """Zoom images in/out"""
        self.cutout_canvas.zoom(factor)
        self.contextual_canvas.zoom(factor)
    
    def reset_zoom(self):
        """Reset zoom level"""
        self.cutout_canvas.reset_zoom()
        self.contextual_canvas.reset_zoom()
    
    def export_selected(self):
        """Export selected images"""
        # Implementation for exporting selected images
        pass
    
    def export_all(self):
        """Export all images"""
        if not self.results:
            messagebox.showwarning("No Results", "No results to export")
            return
        
        output_path = filedialog.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("ZIP files", "*.zip"), ("All files", "*.*")]
        )
        
        if output_path:
            self.file_manager.export_to_zip(self.results, output_path)
            self.update_status(f"Exported to {output_path}")
    
    def open_output_folder(self):
        """Open output folder in file explorer"""
        output_folder = self.output_path_var.get()
        if output_folder and os.path.exists(output_folder):
            os.startfile(output_folder)
    
    def show_help(self):
        """Show help documentation"""
        help_window = tk.Toplevel(self.root)
        help_window.title("User Guide")
        help_window.geometry("600x400")
        
        help_text = """
        AI Jewelry Generator Pro - User Guide
        
        1. Upload Images:
           - Click 'Browse' or drag & drop images
           - Supports JPEG, PNG, WebP formats
           - Maximum file size: 10MB per image
        
        2. Add Description:
           - Describe your jewelry (material, style, stones)
           - Be specific for better results
        
        3. Choose Style:
           - Professional: Clean studio look
           - Luxury: Premium presentation
           - Minimal: Simple, elegant
           - Artistic: Creative styling
           - Studio: Traditional product photography
        
        4. Quality Settings:
           - Quality Boost: AI enhancement for better details
           - HDR Effect: Enhanced lighting and contrast
           - Auto Defect Removal: Remove scratches and dust
        
        5. Generate:
           - Click 'Generate Images' to start processing
           - View results in different tabs
           - Check quality metrics
        
        6. Export:
           - Export selected images or all results
           - Save as ZIP archive
           - Open output folder
        
        Keyboard Shortcuts:
        - Ctrl+O: Open images
        - Ctrl+G: Generate images
        - Ctrl+S: Settings
        - Ctrl+Q: Quit
        """
        
        text_widget = tk.Text(help_window, wrap=tk.WORD, padx=10, pady=10)
        text_widget.pack(fill=tk.BOTH, expand=True)
        text_widget.insert("1.0", help_text)
        text_widget.config(state=tk.DISABLED)
    
    def show_about(self):
        """Show about dialog"""
        messagebox.showinfo(
            "About",
            "AI Jewelry Generator Pro v2.0\n\n"
            "Professional jewelry image generation\n"
            "using advanced AI technology\n\n"
            "© 2024 AI Solutions Inc."
        )
    
    def load_last_session(self):
        """Load last session data"""
        try:
            last_session = self.settings_manager.load_last_session()
            if last_session:
                # Restore files if they still exist
                for file_path in last_session.get('files', []):
                    if os.path.exists(file_path):
                        self.add_files([file_path])
                
                # Restore description
                if last_session.get('description'):
                    self.description_text.insert("1.0", last_session['description'])
                
                # Restore settings
                self.style_var.set(last_session.get('style', 'professional'))
                self.quality_boost_var.set(last_session.get('quality_boost', True))
        except Exception as e:
            self.logger.error(f"Failed to load last session: {e}")
    
    def save_session(self):
        """Save current session"""
        session_data = {
            'files': self.uploaded_files,
            'description': self.description_text.get("1.0", tk.END).strip(),
            'style': self.style_var.get(),
            'quality_boost': self.quality_boost_var.get()
        }
        self.settings_manager.save_session(session_data)
    
    def on_closing(self):
        """Handle window closing"""
        if self.processing:
            if messagebox.askokcancel("Quit", "Processing in progress. Are you sure?"):
                self.save_session()
                self.root.destroy()
        else:
            self.save_session()
            self.root.destroy()
    
    def run(self):
        """Run the application"""
        self.root.mainloop()

if __name__ == "__main__":
    app = JewelryGeneratorApp()
    app.run()