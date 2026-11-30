"""Themed desktop interface for the local legal-text-to-DXF workflow."""

from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageOps, ImageTk
import ttkbootstrap as ttk
from tkinterdnd2 import COPY, DND_FILES, REFUSE_DROP, TkinterDnD

from ..application.service import SurveyProcessingApplicationService
from ..domain.models import CadExportConfig, Point2D, SurveyProcessingResult


class SurveyProcessingWindow:
    def __init__(
        self,
        root: tk.Tk,
        application_service: SurveyProcessingApplicationService,
    ) -> None:
        self._root = root
        self._application_service = application_service
        self._results: queue.Queue[SurveyProcessingResult | Exception] = queue.Queue()
        self._configure_theme(root)

        root.title("DrDeed | Survey to DXF")
        root.geometry("1040x940")
        root.minsize(820, 780)

        container = ttk.Frame(root, padding=(24, 20))
        container.pack(fill=tk.BOTH, expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(6, weight=1)

        header = ttk.Frame(container)
        header.grid(row=0, column=0, sticky=tk.EW, pady=(0, 18))
        header.columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text="DrDeed",
            font=("Segoe UI", 24, "bold"),
            bootstyle="primary",
        ).grid(row=0, column=0, sticky=tk.W)
        ttk.Label(
            header,
            text="Turn legal descriptions into reviewable survey drawings.",
            font=("Segoe UI", 10),
            bootstyle="secondary",
        ).grid(row=1, column=0, sticky=tk.W, pady=(2, 0))
        ttk.Label(
            header,
            text="LOCAL PROCESSING  ·  OLLAMA",
            bootstyle="success",
            padding=(10, 6),
        ).grid(row=0, column=1, rowspan=2, sticky=tk.E)

        source_card = ttk.Frame(
            container,
            padding=14,
            bootstyle="light",
        )
        source_card.grid(row=1, column=0, sticky=tk.EW, pady=(0, 12))
        source_card.columnconfigure(0, weight=1)
        ttk.Label(
            source_card,
            text="1  |  CHOOSE A SOURCE",
            font=("Segoe UI", 10, "bold"),
            bootstyle="primary",
        ).grid(row=0, column=0, sticky=tk.W, pady=(0, 8))

        self._source_tabs = ttk.Notebook(source_card, bootstyle="primary")
        self._source_tabs.grid(row=1, column=0, sticky=tk.EW)
        document_tab = ttk.Frame(self._source_tabs, padding=(12, 14))
        text_tab = ttk.Frame(self._source_tabs, padding=(12, 14))
        self._source_tabs.add(document_tab, text="Upload document")
        self._source_tabs.add(text_tab, text="Paste text")

        self._document_path = tk.StringVar()
        document_tab.columnconfigure(0, weight=3)
        document_tab.columnconfigure(2, weight=2)
        document_tab.rowconfigure(1, weight=1)
        ttk.Label(
            document_tab,
            text="Drop a file or browse to select a survey document.",
            bootstyle="secondary",
        ).grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 8))

        self._drop_zone = ttk.Frame(
            document_tab,
            padding=(16, 14),
            bootstyle="secondary",
        )
        self._drop_zone.grid(
            row=1,
            column=0,
            sticky=tk.NSEW,
            padx=(0, 12),
            pady=(0, 10),
        )
        self._drop_hint = tk.StringVar(value="Drop an image or document here")
        drop_title = ttk.Label(
            self._drop_zone,
            textvariable=self._drop_hint,
            font=("Segoe UI", 12, "bold"),
            bootstyle="primary",
            anchor=tk.CENTER,
        )
        drop_title.pack(fill=tk.X, pady=(0, 5))
        self._browse_button = ttk.Button(
            self._drop_zone,
            text="Browse files…",
            command=self._choose_document,
            bootstyle="secondary-outline",
        )
        self._browse_button.pack()
        for drop_target in (self._drop_zone, drop_title):
            self._register_drop_target(drop_target)
        self._register_drop_target(self._browse_button)

        ttk.Separator(
            document_tab,
            orient=tk.VERTICAL,
        ).grid(row=1, column=1, sticky=tk.NS, padx=10, pady=4)

        preview_panel = ttk.Frame(
            document_tab,
            padding=10,
            bootstyle="light",
        )
        preview_panel.grid(row=1, column=2, sticky=tk.NSEW, padx=(10, 0))
        preview_panel.columnconfigure(0, weight=1)
        ttk.Label(
            preview_panel,
            text="IMAGE PREVIEW",
            font=("Segoe UI", 8, "bold"),
            bootstyle="secondary",
        ).grid(row=0, column=0, sticky=tk.W, pady=(0, 6))
        self._preview_image: ImageTk.PhotoImage | None = None
        self._preview_label = ttk.Label(
            preview_panel,
            text="Image preview will appear here.",
            anchor=tk.CENTER,
            justify=tk.CENTER,
            bootstyle="secondary",
        )
        self._preview_label.grid(row=1, column=0, sticky=tk.NSEW)

        text_tab.columnconfigure(0, weight=1)
        text_tab.rowconfigure(1, weight=1)
        ttk.Label(
            text_tab,
            text="Paste the legal description below.",
            bootstyle="secondary",
        ).grid(row=0, column=0, sticky=tk.W, pady=(0, 8))
        text_editor_frame = ttk.Frame(text_tab, bootstyle="secondary")
        text_editor_frame.grid(row=1, column=0, sticky=tk.NSEW)
        text_editor_frame.columnconfigure(0, weight=1)
        text_editor_frame.rowconfigure(0, weight=1)
        self._source_text = tk.Text(
            text_editor_frame,
            height=7,
            wrap=tk.WORD,
            undo=True,
            font=("Segoe UI", 10),
            relief=tk.FLAT,
            padx=10,
            pady=8,
            background="#FFFFFF",
            foreground="#212529",
            insertbackground="#212529",
        )
        self._source_text.grid(row=0, column=0, sticky=tk.NSEW, padx=(1, 0), pady=1)
        source_scrollbar = ttk.Scrollbar(
            text_editor_frame,
            command=self._source_text.yview,
        )
        source_scrollbar.grid(row=0, column=1, sticky=tk.NS, pady=1)
        self._source_text.configure(yscrollcommand=source_scrollbar.set)

        settings_card = ttk.Frame(
            container,
            padding=14,
            bootstyle="light",
        )
        settings_card.grid(row=2, column=0, sticky=tk.EW, pady=(0, 12))
        ttk.Label(
            settings_card,
            text="2  |  SURVEY SETTINGS",
            font=("Segoe UI", 10, "bold"),
            bootstyle="primary",
        ).grid(row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 8))
        for column in range(3):
            settings_card.columnconfigure(column, weight=1)
        self._easting = self._add_field(
            settings_card,
            0,
            "Point of beginning · easting",
            "0",
            row=1,
        )
        self._northing = self._add_field(
            settings_card,
            1,
            "Point of beginning · northing",
            "0",
            row=1,
        )
        self._threshold = self._add_field(
            settings_card,
            2,
            "Minimum precision denominator",
            "5000",
            row=1,
        )

        output_card = ttk.Frame(
            container,
            padding=14,
            bootstyle="light",
        )
        output_card.grid(row=3, column=0, sticky=tk.EW, pady=(0, 12))
        output_card.columnconfigure(0, weight=1)
        ttk.Label(
            output_card,
            text="3  |  DXF OUTPUT",
            font=("Segoe UI", 10, "bold"),
            bootstyle="primary",
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 8))
        self._output_path = tk.StringVar(value=str(Path.cwd() / "traverse.dxf"))
        ttk.Entry(
            output_card,
            textvariable=self._output_path,
            bootstyle="primary",
        ).grid(row=1, column=0, sticky=tk.EW, padx=(0, 8))
        ttk.Button(
            output_card,
            text="Choose location…",
            command=self._choose_output,
            bootstyle="secondary-outline",
        ).grid(row=1, column=1, sticky=tk.E)

        action_row = ttk.Frame(container)
        action_row.grid(row=4, column=0, sticky=tk.EW, pady=(0, 12))
        action_row.columnconfigure(1, weight=1)
        self._run_button = ttk.Button(
            action_row,
            text="Process survey",
            command=self._start_processing,
            bootstyle="success",
            padding=(18, 10),
        )
        self._run_button.grid(row=0, column=0, sticky=tk.W)
        self._status = tk.StringVar(value="Ready when you are.")
        self._status_label = ttk.Label(
            action_row,
            textvariable=self._status,
            bootstyle="secondary",
            wraplength=560,
        )
        self._status_label.grid(row=0, column=1, sticky=tk.E, padx=(16, 0))
        self._progress = ttk.Progressbar(
            container,
            mode="indeterminate",
            bootstyle="success-striped",
        )
        self._progress.grid(row=5, column=0, sticky=tk.EW, pady=(0, 12))
        self._progress.grid_remove()

        results_card = ttk.Frame(
            container,
            padding=14,
            bootstyle="light",
        )
        results_card.grid(row=6, column=0, sticky=tk.NSEW)
        results_card.columnconfigure(0, weight=1)
        results_card.rowconfigure(3, weight=1)
        ttk.Label(
            results_card,
            text="RESULTS",
            font=("Segoe UI", 10, "bold"),
            bootstyle="primary",
        ).grid(row=0, column=0, sticky=tk.W, pady=(0, 8))

        metrics = ttk.Frame(results_card)
        metrics.grid(row=1, column=0, sticky=tk.EW, pady=(0, 10))
        metric_titles = ("CALLS", "CLOSURE", "PRECISION", "CORRECTIONS")
        self._metric_values = {
            "calls": tk.StringVar(value="—"),
            "closure": tk.StringVar(value="—"),
            "precision": tk.StringVar(value="—"),
            "corrections": tk.StringVar(value="—"),
        }
        metric_keys = tuple(self._metric_values)
        for column, (title, key) in enumerate(zip(metric_titles, metric_keys)):
            metrics.columnconfigure(column, weight=1)
            card = ttk.Frame(metrics, padding=(12, 9), bootstyle="light")
            card.grid(
                row=0,
                column=column,
                sticky=tk.EW,
                padx=(0 if column == 0 else 5, 5 if column < 3 else 0),
            )
            ttk.Label(
                card,
                text=title,
                font=("Segoe UI", 8, "bold"),
                bootstyle="secondary",
            ).pack(anchor=tk.W)
            ttk.Label(
                card,
                textvariable=self._metric_values[key],
                font=("Segoe UI", 12, "bold"),
            ).pack(anchor=tk.W, pady=(3, 0))

        self._result_note = tk.StringVar(
            value="Your processed calls and closure summary will appear here."
        )
        ttk.Label(
            results_card,
            textvariable=self._result_note,
            bootstyle="secondary",
            wraplength=900,
        ).grid(row=2, column=0, sticky=tk.EW, pady=(0, 8))

        table_frame = ttk.Frame(results_card)
        table_frame.grid(row=3, column=0, sticky=tk.NSEW)
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        self._calls_table = ttk.Treeview(
            table_frame,
            columns=("number", "call", "source"),
            show="headings",
            height=6,
            bootstyle="primary",
        )
        self._calls_table.heading("number", text="#")
        self._calls_table.heading("call", text="Parsed call")
        self._calls_table.heading("source", text="Source text")
        self._calls_table.column(
            "number",
            width=55,
            minwidth=45,
            stretch=False,
            anchor=tk.CENTER,
        )
        self._calls_table.column("call", width=260, minwidth=180)
        self._calls_table.column("source", width=520, minwidth=220)
        self._calls_table.tag_configure("skipped", foreground="#a15c00")
        self._calls_table.grid(row=0, column=0, sticky=tk.NSEW)
        table_scrollbar = ttk.Scrollbar(
            table_frame,
            command=self._calls_table.yview,
        )
        table_scrollbar.grid(row=0, column=1, sticky=tk.NS)
        self._calls_table.configure(yscrollcommand=table_scrollbar.set)

    @staticmethod
    def _add_field(
        parent: ttk.Frame,
        column: int,
        label: str,
        initial_value: str,
        row: int = 0,
    ) -> ttk.Entry:
        ttk.Label(
            parent,
            text=label,
            bootstyle="secondary",
        ).grid(row=row, column=column, sticky=tk.W, padx=(0, 12), pady=(0, 5))
        entry = ttk.Entry(parent, bootstyle="primary")
        entry.insert(0, initial_value)
        entry.grid(row=row + 1, column=column, sticky=tk.EW, padx=(0, 12))
        return entry

    @staticmethod
    def _configure_theme(root: tk.Tk) -> None:
        background = "#F3F6F9"
        root.configure(background=background)
        style = ttk.Style()
        for frame_style in ("TFrame", "light.TFrame", "secondary.TFrame"):
            style.configure(frame_style, background=background)
        for label_style in (
            "TLabel",
            "primary.TLabel",
            "secondary.TLabel",
            "success.TLabel",
            "info.TLabel",
            "warning.TLabel",
            "danger.TLabel",
        ):
            style.configure(label_style, background=background)

    def _choose_output(self) -> None:
        chosen = filedialog.asksaveasfilename(
            title="Save traverse DXF",
            defaultextension=".dxf",
            filetypes=[("DXF drawing", "*.dxf")],
            initialfile=Path(self._output_path.get()).name,
        )
        if chosen:
            self._output_path.set(chosen)

    def _choose_document(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Choose a survey document",
            filetypes=[
                ("Supported documents", "*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.docx *.doc"),
                ("PDF", "*.pdf"),
                ("Images", "*.png *.jpg *.jpeg *.tif *.tiff"),
                ("Word", "*.docx *.doc"),
            ],
        )
        if chosen:
            self._set_document(chosen)

    def _register_drop_target(self, widget: tk.Misc) -> None:
        widget.drop_target_register(DND_FILES)
        widget.dnd_bind("<<Drop>>", self._on_file_drop)

    def _on_file_drop(self, event: tk.Event) -> str:
        dropped_paths = self._root.tk.splitlist(getattr(event, "data", ""))
        if len(dropped_paths) != 1:
            messagebox.showwarning(
                "Choose one file",
                "Drop one supported document at a time.",
                parent=self._root,
            )
            return REFUSE_DROP
        return COPY if self._set_document(dropped_paths[0]) else REFUSE_DROP

    def _set_document(self, file_path: str) -> bool:
        path = Path(file_path).expanduser()
        supported_extensions = {
            ".pdf",
            ".png",
            ".jpg",
            ".jpeg",
            ".tif",
            ".tiff",
            ".docx",
            ".doc",
        }
        if not path.is_file():
            messagebox.showerror(
                "File not found",
                f"The selected file does not exist:\n{path}",
                parent=self._root,
            )
            return False
        if path.suffix.lower() not in supported_extensions:
            messagebox.showerror(
                "Unsupported file",
                "Choose a PDF, Word document, PNG, JPEG, or TIFF image.",
                parent=self._root,
            )
            return False

        self._document_path.set(str(path.resolve()))
        self._source_tabs.select(0)
        self._drop_hint.set(f"Selected: {path.name}")
        self._set_status(f"Source selected: {path.name}", "info")
        self._show_image_preview(path)
        return True

    def _show_image_preview(self, path: Path) -> None:
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
            self._preview_image = None
            self._preview_label.configure(
                image="",
                text="Preview is available for image files.",
            )
            return

        try:
            with Image.open(path) as source:
                preview = ImageOps.exif_transpose(source)
                preview.thumbnail((280, 170), Image.Resampling.LANCZOS)
                self._preview_image = ImageTk.PhotoImage(
                    preview.copy(),
                    master=self._root,
                )
        except (OSError, ValueError) as error:
            self._preview_image = None
            self._preview_label.configure(
                image="",
                text="Image preview could not be loaded.",
            )
            self._set_status(f"Image selected, but preview failed: {error}", "warning")
            return

        self._preview_label.configure(image=self._preview_image, text="")

    def _set_status(self, message: str, style: str = "secondary") -> None:
        self._status.set(message)
        self._status_label.configure(bootstyle=style)

    def _start_processing(self) -> None:
        output_path = self._output_path.get().strip()
        source_index = self._source_tabs.index(self._source_tabs.select())
        document_path = self._document_path.get().strip() if source_index == 0 else ""
        raw_text = (
            self._source_text.get("1.0", tk.END).strip()
            if source_index == 1
            else ""
        )
        if not raw_text and not document_path:
            messagebox.showerror(
                "Missing source",
                "Choose a document or paste legal-description text first.",
                parent=self._root,
            )
            return
        if not output_path:
            messagebox.showerror(
                "Missing output path",
                "Choose a DXF output path.",
                parent=self._root,
            )
            return

        try:
            pob = Point2D(
                easting=float(self._easting.get()),
                northing=float(self._northing.get()),
            )
            threshold = float(self._threshold.get())
            config = CadExportConfig(Path(output_path))
        except ValueError as error:
            messagebox.showerror(
                "Invalid input",
                str(error),
                parent=self._root,
            )
            return

        self._run_button.configure(state=tk.DISABLED)
        self._set_status("Processing source, checking calls, and preparing DXF…", "info")
        self._progress.grid()
        self._progress.start(12)
        worker = threading.Thread(
            target=self._process_in_background,
            args=(raw_text, document_path, pob, threshold, config),
            daemon=True,
        )
        worker.start()
        self._root.after(100, self._poll_results)

    def _process_in_background(
        self,
        raw_text: str,
        document_path: str,
        pob: Point2D,
        threshold: float,
        config: CadExportConfig,
    ) -> None:
        try:
            if document_path:
                result = self._application_service.process_survey_document_path(
                    document_path,
                    pob,
                    threshold,
                    config,
                )
            else:
                result = self._application_service.process_survey_text(
                    raw_text,
                    pob,
                    threshold,
                    config,
                )
        except Exception as error:
            self._results.put(error)
        else:
            self._results.put(result)

    def _poll_results(self) -> None:
        try:
            result = self._results.get_nowait()
        except queue.Empty:
            self._root.after(100, self._poll_results)
            return

        self._progress.stop()
        self._progress.grid_remove()
        self._run_button.configure(state=tk.NORMAL)
        if isinstance(result, Exception):
            self._set_status("Processing failed. See the error details.", "danger")
            messagebox.showerror(
                "Survey processing failed",
                str(result),
                parent=self._root,
            )
            return

        self._show_result(result)

    def _show_result(self, result: SurveyProcessingResult) -> None:
        report = result.closure_report
        self._metric_values["calls"].set(str(len(result.traverse.calls)))
        self._metric_values["corrections"].set(str(result.correction_attempts))

        if report is None:
            closure_text = "Not evaluated"
            precision_text = "—"
        else:
            closure_text = "Passed" if report.is_acceptable() else "Review"
            precision_text = f"1:{report.precision_ratio:g}"
        self._metric_values["closure"].set(closure_text)
        self._metric_values["precision"].set(precision_text)

        for row in self._calls_table.get_children():
            self._calls_table.delete(row)
        for call in result.traverse.calls:
            skip_reason = call.get_skip_reason()
            if skip_reason is not None:
                description = f"Skipped · {skip_reason}"
                tags = ("skipped",)
            elif call.is_curve():
                curve_details = []
                if call.curve_direction is not None:
                    curve_details.append(call.curve_direction.value)
                if call.radius is not None:
                    curve_details.append(f"R {call.radius.value:g}")
                if call.arc_length is not None:
                    curve_details.append(f"arc {call.arc_length.value:g}")
                if call.chord_bearing is not None and call.chord_distance is not None:
                    curve_details.append(
                        f"chord {call.chord_bearing.to_quadrant_text()} / "
                        f"{call.chord_distance.value:g}"
                    )
                description = "Curve · " + " · ".join(curve_details)
                tags = ()
            elif call.bearing is None or call.distance is None:
                description = "Incomplete call"
                tags = ("skipped",)
            else:
                description = (
                    f"{call.bearing.to_quadrant_text()} · "
                    f"{call.distance.value:g}"
                )
                tags = ()
            self._calls_table.insert(
                "",
                tk.END,
                values=(
                    call.sequence_index,
                    description,
                    call.raw_text or "—",
                ),
                tags=tags,
            )

        point_of_beginning = (
            result.traverse.point_of_beginning_desc or "(not stated)"
        )
        if report is None:
            message = (
                "Partial traverse. Closure was not evaluated because calls were "
                "skipped; geometry after a skipped course may be offset."
            )
            self._result_note.set(
                f"{message}  Point of beginning: {point_of_beginning}"
            )
            if result.output_file_path:
                self._set_status(
                    "Partial DXF created. Review the skipped-call markers.",
                    "warning",
                )
            else:
                self._set_status("Partial traverse could not be exported.", "danger")
        elif result.output_file_path is None:
            self._result_note.set(
                f"Closure did not meet the requested threshold. "
                f"Point of beginning: {point_of_beginning}"
            )
            self._set_status(
                "Review required. No DXF was written because closure failed.",
                "warning",
            )
        else:
            self._result_note.set(
                f"Point of beginning: {point_of_beginning}  ·  "
                f"DXF: {result.output_file_path}"
            )
            self._set_status("Processing complete. DXF is ready.", "success")


def run_ui(application_service: SurveyProcessingApplicationService) -> None:
    root = TkinterDnD.Tk()
    ttk.Style(theme="flatly")
    SurveyProcessingWindow(root, application_service)
    root.mainloop()
