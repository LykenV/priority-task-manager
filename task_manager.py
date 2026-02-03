#!/usr/bin/env python3
"""
Priority Task Manager with Branching Logic
A clean desktop app for managing tasks with dependencies and reminders
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime, timedelta
import threading
import time

class Task:
    def __init__(self, title, priority="Medium", description="", deadline=None, dependencies=None, task_id=None):
        self.id = task_id or str(int(time.time() * 1000))
        self.title = title
        self.priority = priority  # High, Medium, Low
        self.description = description
        self.deadline = deadline
        self.completed = False
        self.created_at = datetime.now().isoformat()
        self.dependencies = dependencies or []  # List of task IDs that must be completed first
        self.unlocked_by = []  # Tasks that will be unlocked when this completes
        
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'priority': self.priority,
            'description': self.description,
            'deadline': self.deadline,
            'completed': self.completed,
            'created_at': self.created_at,
            'dependencies': self.dependencies,
            'unlocked_by': self.unlocked_by
        }
    
    @classmethod
    def from_dict(cls, data):
        task = cls(
            title=data['title'],
            priority=data['priority'],
            description=data.get('description', ''),
            deadline=data.get('deadline'),
            dependencies=data.get('dependencies', []),
            task_id=data['id']
        )
        task.completed = data.get('completed', False)
        task.created_at = data.get('created_at', datetime.now().isoformat())
        task.unlocked_by = data.get('unlocked_by', [])
        return task

class TaskManager:
    def __init__(self):
        self.tasks = {}
        self.data_file = os.path.expanduser('~/.task_manager_data.json')
        self.load_tasks()
        
    def add_task(self, task):
        self.tasks[task.id] = task
        self.save_tasks()
        
    def delete_task(self, task_id):
        if task_id in self.tasks:
            del self.tasks[task_id]
            # Remove this task from other tasks' dependencies
            for task in self.tasks.values():
                if task_id in task.dependencies:
                    task.dependencies.remove(task_id)
                if task_id in task.unlocked_by:
                    task.unlocked_by.remove(task_id)
            self.save_tasks()
            
    def complete_task(self, task_id):
        if task_id in self.tasks:
            self.tasks[task_id].completed = True
            self.save_tasks()
            
    def uncomplete_task(self, task_id):
        if task_id in self.tasks:
            self.tasks[task_id].completed = False
            self.save_tasks()
            
    def is_task_available(self, task_id):
        """Check if a task's dependencies are met"""
        task = self.tasks.get(task_id)
        if not task:
            return False
        
        for dep_id in task.dependencies:
            if dep_id in self.tasks and not self.tasks[dep_id].completed:
                return False
        return True
    
    def get_available_tasks(self):
        """Get all tasks that are not completed and have their dependencies met"""
        return [task for task in self.tasks.values() 
                if not task.completed and self.is_task_available(task.id)]
    
    def get_blocked_tasks(self):
        """Get tasks that are blocked by dependencies"""
        return [task for task in self.tasks.values() 
                if not task.completed and not self.is_task_available(task.id)]
    
    def save_tasks(self):
        data = {task_id: task.to_dict() for task_id, task in self.tasks.items()}
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)
            
    def load_tasks(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    self.tasks = {task_id: Task.from_dict(task_data) 
                                 for task_id, task_data in data.items()}
            except Exception as e:
                print(f"Error loading tasks: {e}")
                self.tasks = {}

class TaskManagerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Priority Task Manager")
        self.root.geometry("1000x700")
        
        # Arifureta theme colors
        self.bg_dark = '#1a1a1a'
        self.bg_medium = '#2d2d2d'
        self.bg_light = '#3d3d3d'
        self.accent_red = '#e74c3c'
        self.accent_orange = '#ff6b35'
        self.accent_gold = '#f39c12'
        self.text_light = '#ecf0f1'
        self.text_dim = '#95a5a6'
        
        # Configure root window
        self.root.configure(bg=self.bg_dark)
        
        self.manager = TaskManager()
        self.reminder_thread = None
        self.running = True
        
        self.setup_styles()
        self.setup_ui()
        self.refresh_task_list()
        self.start_reminder_system()
    
    def setup_styles(self):
        """Configure ttk styles for Arifureta theme"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('.',
                       background=self.bg_medium,
                       foreground=self.text_light,
                       fieldbackground=self.bg_light,
                       bordercolor=self.accent_red,
                       darkcolor=self.bg_dark,
                       lightcolor=self.bg_light,
                       troughcolor=self.bg_dark,
                       focuscolor=self.accent_orange,
                       selectbackground=self.accent_red,
                       selectforeground=self.text_light)
        
        # Frame
        style.configure('TFrame', background=self.bg_dark)
        
        # Label
        style.configure('TLabel', 
                       background=self.bg_dark, 
                       foreground=self.text_light,
                       font=('Arial', 10))
        
        style.configure('Title.TLabel',
                       background=self.bg_dark,
                       foreground=self.accent_orange,
                       font=('Arial', 22, 'bold'))
        
        # Button
        style.configure('TButton',
                       background=self.bg_medium,
                       foreground=self.text_light,
                       bordercolor=self.accent_red,
                       focuscolor=self.accent_orange,
                       font=('Arial', 10, 'bold'),
                       padding=10)
        
        style.map('TButton',
                 background=[('active', self.accent_red), ('pressed', self.accent_orange)],
                 foreground=[('active', self.text_light)])
        
        # Notebook (tabs)
        style.configure('TNotebook', 
                       background=self.bg_dark,
                       bordercolor=self.accent_red,
                       tabmargins=[2, 5, 2, 0])
        
        style.configure('TNotebook.Tab',
                       background=self.bg_medium,
                       foreground=self.text_dim,
                       padding=[20, 10],
                       font=('Arial', 10, 'bold'))
        
        style.map('TNotebook.Tab',
                 background=[('selected', self.accent_red)],
                 foreground=[('selected', self.text_light)],
                 expand=[('selected', [1, 1, 1, 0])])
        
        # Treeview
        style.configure('Treeview',
                       background=self.bg_light,
                       foreground=self.text_light,
                       fieldbackground=self.bg_light,
                       bordercolor=self.accent_red,
                       font=('Arial', 10))
        
        style.configure('Treeview.Heading',
                       background=self.bg_medium,
                       foreground=self.accent_orange,
                       bordercolor=self.accent_red,
                       font=('Arial', 10, 'bold'))
        
        style.map('Treeview',
                 background=[('selected', self.accent_red)],
                 foreground=[('selected', self.text_light)])
        
        style.map('Treeview.Heading',
                 background=[('active', self.accent_orange)])
        
        # Entry
        style.configure('TEntry',
                       fieldbackground=self.bg_light,
                       foreground=self.text_light,
                       bordercolor=self.accent_red,
                       insertcolor=self.accent_orange)
        
        # Combobox
        style.configure('TCombobox',
                       fieldbackground=self.bg_light,
                       background=self.bg_medium,
                       foreground=self.text_light,
                       arrowcolor=self.accent_orange,
                       bordercolor=self.accent_red)
        
        style.map('TCombobox',
                 fieldbackground=[('readonly', self.bg_light)],
                 selectbackground=[('readonly', self.bg_light)],
                 selectforeground=[('readonly', self.text_light)])
        
    def setup_ui(self):
        # Priority colors with Arifureta theme
        self.priority_colors = {
            'High': '#c0392b',      # Deep red
            'Medium': '#d35400',    # Dark orange
            'Low': '#27ae60'        # Green
        }
        
        # Main container
        main_frame = tk.Frame(self.root, bg=self.bg_dark)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header with gradient effect (simulated with overlapping frames)
        header_frame = tk.Frame(main_frame, bg=self.bg_dark, height=100)
        header_frame.pack(fill=tk.X, pady=(0, 0))
        header_frame.pack_propagate(False)
        
        # Gradient bars
        gradient_colors = ['#e74c3c', '#e67e22', '#f39c12', '#e67e22', '#e74c3c']
        gradient_bar = tk.Frame(header_frame, height=4, bg=self.bg_dark)
        gradient_bar.pack(fill=tk.X)
        
        for i, color in enumerate(gradient_colors):
            bar = tk.Frame(gradient_bar, height=4, bg=color)
            bar.place(relx=i/len(gradient_colors), rely=0, relwidth=1/len(gradient_colors), relheight=1)
        
        # Title with glow effect
        title_container = tk.Frame(header_frame, bg=self.bg_dark)
        title_container.pack(expand=True)
        
        title_label = tk.Label(title_container, 
                              text="PRIORITY TASK MANAGER",
                              font=('Arial', 26, 'bold'),
                              fg=self.accent_orange,
                              bg=self.bg_dark)
        title_label.pack(pady=10)
        
        subtitle_label = tk.Label(title_container,
                                 text="Organize • Prioritize • Conquer",
                                 font=('Arial', 11, 'italic'),
                                 fg=self.text_dim,
                                 bg=self.bg_dark)
        subtitle_label.pack()
        
        # Content frame
        content_frame = tk.Frame(main_frame, bg=self.bg_dark)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Button frame with styled buttons
        button_frame = tk.Frame(content_frame, bg=self.bg_dark)
        button_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Custom styled buttons
        self.create_gradient_button(button_frame, "➕ NEW TASK", 
                                    self.show_add_task_dialog).pack(side=tk.LEFT, padx=5)
        self.create_gradient_button(button_frame, "🗑️ DELETE", 
                                    self.delete_selected_task).pack(side=tk.LEFT, padx=5)
        self.create_gradient_button(button_frame, "🔄 REFRESH", 
                                    self.refresh_task_list).pack(side=tk.LEFT, padx=5)
        
        # Stats display
        stats_frame = tk.Frame(button_frame, bg=self.bg_dark)
        stats_frame.pack(side=tk.RIGHT, padx=10)
        
        self.stats_label = tk.Label(stats_frame,
                                   text="",
                                   font=('Arial', 10, 'bold'),
                                   fg=self.accent_gold,
                                   bg=self.bg_dark)
        self.stats_label.pack()
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(content_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Available Tasks Tab
        self.available_frame = tk.Frame(self.notebook, bg=self.bg_dark)
        self.notebook.add(self.available_frame, text="📋 AVAILABLE")
        self.setup_task_list(self.available_frame, "available")
        
        # Blocked Tasks Tab
        self.blocked_frame = tk.Frame(self.notebook, bg=self.bg_dark)
        self.notebook.add(self.blocked_frame, text="🔒 BLOCKED")
        self.setup_task_list(self.blocked_frame, "blocked")
        
        # Completed Tasks Tab
        self.completed_frame = tk.Frame(self.notebook, bg=self.bg_dark)
        self.notebook.add(self.completed_frame, text="✓ COMPLETED")
        self.setup_task_list(self.completed_frame, "completed")
        
        # Update stats
        self.update_stats()
    
    def create_gradient_button(self, parent, text, command):
        """Create a custom styled button with hover effect"""
        btn_frame = tk.Frame(parent, bg=self.accent_red, relief=tk.FLAT)
        
        btn = tk.Button(btn_frame,
                       text=text,
                       command=command,
                       font=('Arial', 11, 'bold'),
                       fg=self.text_light,
                       bg=self.accent_red,
                       activebackground=self.accent_orange,
                       activeforeground=self.text_light,
                       relief=tk.FLAT,
                       cursor='hand2',
                       padx=20,
                       pady=10,
                       borderwidth=0)
        btn.pack(padx=2, pady=2)
        
        # Hover effects
        def on_enter(e):
            btn.config(bg=self.accent_orange)
        
        def on_leave(e):
            btn.config(bg=self.accent_red)
        
        btn.bind('<Enter>', on_enter)
        btn.bind('<Leave>', on_leave)
        
        return btn_frame
    
    def update_stats(self):
        """Update the statistics display"""
        total = len(self.manager.tasks)
        completed = len([t for t in self.manager.tasks.values() if t.completed])
        available = len(self.manager.get_available_tasks())
        blocked = len(self.manager.get_blocked_tasks())
        
        stats_text = f"Total: {total} | Available: {available} | Blocked: {blocked} | Done: {completed}"
        self.stats_label.config(text=stats_text)
        
    def setup_task_list(self, parent, list_type):
        # Container frame
        container = tk.Frame(parent, bg=self.bg_dark)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create treeview
        tree = ttk.Treeview(container, 
                           columns=('Priority', 'Title', 'Deadline', 'Dependencies'), 
                           show='tree headings', 
                           height=15)
        
        tree.heading('#0', text='STATUS')
        tree.heading('Priority', text='PRIORITY')
        tree.heading('Title', text='TASK')
        tree.heading('Deadline', text='DEADLINE')
        tree.heading('Dependencies', text='DEPENDENCIES')
        
        tree.column('#0', width=80)
        tree.column('Priority', width=100)
        tree.column('Title', width=350)
        tree.column('Deadline', width=150)
        tree.column('Dependencies', width=200)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(container, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double-click to toggle completion
        tree.bind('<Double-1>', lambda e: self.toggle_task_completion(tree))
        
        # Store reference
        setattr(self, f'{list_type}_tree', tree)
        
    def refresh_task_list(self):
        """Refresh all task lists"""
        # Clear all trees
        for tree_name in ['available_tree', 'blocked_tree', 'completed_tree']:
            tree = getattr(self, tree_name)
            for item in tree.get_children():
                tree.delete(item)
        
        # Available tasks
        for task in sorted(self.manager.get_available_tasks(), 
                          key=lambda t: ['High', 'Medium', 'Low'].index(t.priority)):
            self.insert_task(self.available_tree, task)
        
        # Blocked tasks
        for task in sorted(self.manager.get_blocked_tasks(),
                          key=lambda t: ['High', 'Medium', 'Low'].index(t.priority)):
            self.insert_task(self.blocked_tree, task)
        
        # Completed tasks
        completed = [t for t in self.manager.tasks.values() if t.completed]
        for task in sorted(completed, key=lambda t: t.created_at, reverse=True):
            self.insert_task(self.completed_tree, task)
        
        # Update stats
        self.update_stats()
    
    def insert_task(self, tree, task):
        """Insert a task into a treeview"""
        status = '✓' if task.completed else '○'
        deadline_str = task.deadline if task.deadline else '-'
        
        # Get dependency info
        dep_info = ''
        if task.dependencies:
            blocked_by = [self.manager.tasks[dep_id].title 
                         for dep_id in task.dependencies 
                         if dep_id in self.manager.tasks and not self.manager.tasks[dep_id].completed]
            if blocked_by:
                dep_info = f"Waiting on: {', '.join(blocked_by[:2])}"
                if len(blocked_by) > 2:
                    dep_info += '...'
        
        # Tag for coloring
        tag = task.priority.lower()
        
        tree.insert('', tk.END, text=status, 
                   values=(task.priority, task.title, deadline_str, dep_info),
                   tags=(tag, task.id))
        
        # Configure tag colors
        tree.tag_configure(tag, background=self.priority_colors.get(task.priority, '#ffffff'))
    
    def show_add_task_dialog(self):
        """Show dialog to add a new task"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New Task")
        dialog.geometry("550x500")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg=self.bg_dark)
        
        # Header
        header = tk.Frame(dialog, bg=self.accent_red, height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        header_label = tk.Label(header, 
                               text="CREATE NEW TASK",
                               font=('Arial', 16, 'bold'),
                               fg=self.text_light,
                               bg=self.accent_red)
        header_label.pack(expand=True)
        
        # Content frame
        content = tk.Frame(dialog, bg=self.bg_dark)
        content.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Title
        tk.Label(content, text="Task Title:", 
                font=('Arial', 10, 'bold'),
                fg=self.text_light, 
                bg=self.bg_dark).grid(row=0, column=0, sticky=tk.W, pady=5)
        title_entry = tk.Entry(content, width=40, 
                              font=('Arial', 10),
                              bg=self.bg_light,
                              fg=self.text_light,
                              insertbackground=self.accent_orange,
                              relief=tk.FLAT,
                              borderwidth=2)
        title_entry.grid(row=0, column=1, pady=5, ipady=5)
        title_entry.focus()
        
        # Description
        tk.Label(content, text="Description:", 
                font=('Arial', 10, 'bold'),
                fg=self.text_light, 
                bg=self.bg_dark).grid(row=1, column=0, sticky=tk.NW, pady=5)
        desc_text = tk.Text(content, width=40, height=4,
                           font=('Arial', 10),
                           bg=self.bg_light,
                           fg=self.text_light,
                           insertbackground=self.accent_orange,
                           relief=tk.FLAT,
                           borderwidth=2)
        desc_text.grid(row=1, column=1, pady=5)
        
        # Priority
        tk.Label(content, text="Priority:", 
                font=('Arial', 10, 'bold'),
                fg=self.text_light, 
                bg=self.bg_dark).grid(row=2, column=0, sticky=tk.W, pady=5)
        priority_var = tk.StringVar(value="Medium")
        priority_combo = ttk.Combobox(content, textvariable=priority_var, 
                                     values=['High', 'Medium', 'Low'], 
                                     state='readonly',
                                     width=37)
        priority_combo.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        # Deadline
        tk.Label(content, text="Deadline:", 
                font=('Arial', 10, 'bold'),
                fg=self.text_light, 
                bg=self.bg_dark).grid(row=3, column=0, sticky=tk.W, pady=5)
        deadline_frame = tk.Frame(content, bg=self.bg_dark)
        deadline_frame.grid(row=3, column=1, sticky=tk.W, pady=5)
        
        deadline_entry = tk.Entry(deadline_frame, width=20,
                                 font=('Arial', 10),
                                 bg=self.bg_light,
                                 fg=self.text_light,
                                 insertbackground=self.accent_orange,
                                 relief=tk.FLAT,
                                 borderwidth=2)
        deadline_entry.pack(side=tk.LEFT, ipady=5)
        tk.Label(deadline_frame, text="(YYYY-MM-DD HH:MM)",
                font=('Arial', 9),
                fg=self.text_dim,
                bg=self.bg_dark).pack(side=tk.LEFT, padx=5)
        
        # Dependencies
        tk.Label(content, text="Dependencies:", 
                font=('Arial', 10, 'bold'),
                fg=self.text_light, 
                bg=self.bg_dark).grid(row=4, column=0, sticky=tk.NW, pady=5)
        dep_frame = tk.Frame(content, bg=self.bg_dark)
        dep_frame.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Listbox for selecting dependencies
        dep_listbox = tk.Listbox(dep_frame, height=5, selectmode=tk.MULTIPLE,
                                font=('Arial', 9),
                                bg=self.bg_light,
                                fg=self.text_light,
                                selectbackground=self.accent_red,
                                selectforeground=self.text_light,
                                relief=tk.FLAT,
                                borderwidth=2)
        dep_listbox.pack(fill=tk.BOTH, expand=True)
        
        # Populate with available tasks
        available_tasks = [t for t in self.manager.tasks.values() if not t.completed]
        for task in available_tasks:
            dep_listbox.insert(tk.END, f"{task.title} ({task.priority})")
            dep_listbox.task_ids = getattr(dep_listbox, 'task_ids', [])
            dep_listbox.task_ids.append(task.id)
        
        def save_task():
            title = title_entry.get().strip()
            if not title:
                messagebox.showerror("Error", "Task title is required")
                return
            
            description = desc_text.get("1.0", tk.END).strip()
            priority = priority_var.get()
            deadline = deadline_entry.get().strip() or None
            
            # Get selected dependencies
            selected_indices = dep_listbox.curselection()
            dependencies = [dep_listbox.task_ids[i] for i in selected_indices] if hasattr(dep_listbox, 'task_ids') else []
            
            task = Task(title, priority, description, deadline, dependencies)
            self.manager.add_task(task)
            self.refresh_task_list()
            dialog.destroy()
            
            messagebox.showinfo("Success", f"Task '{title}' added successfully!")
        
        # Buttons
        button_frame = tk.Frame(dialog, bg=self.bg_dark)
        button_frame.pack(pady=20)
        
        self.create_gradient_button(button_frame, "💾 SAVE TASK", save_task).pack(side=tk.LEFT, padx=5)
        self.create_gradient_button(button_frame, "✖ CANCEL", dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def toggle_task_completion(self, tree):
        """Toggle task completion status"""
        selection = tree.selection()
        if not selection:
            return
        
        item = selection[0]
        tags = tree.item(item, 'tags')
        
        # Find task ID in tags
        task_id = None
        for tag in tags:
            if tag in self.manager.tasks:
                task_id = tag
                break
        
        if not task_id:
            return
        
        task = self.manager.tasks[task_id]
        
        if task.completed:
            self.manager.uncomplete_task(task_id)
        else:
            self.manager.complete_task(task_id)
        
        self.refresh_task_list()
    
    def delete_selected_task(self):
        """Delete the currently selected task"""
        # Check which tab is active
        current_tab = self.notebook.select()
        tab_text = self.notebook.tab(current_tab, "text")
        
        if "Available" in tab_text:
            tree = self.available_tree
        elif "Blocked" in tab_text:
            tree = self.blocked_tree
        else:
            tree = self.completed_tree
        
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a task to delete")
            return
        
        item = selection[0]
        tags = tree.item(item, 'tags')
        
        # Find task ID
        task_id = None
        for tag in tags:
            if tag in self.manager.tasks:
                task_id = tag
                break
        
        if not task_id:
            return
        
        task_title = self.manager.tasks[task_id].title
        
        if messagebox.askyesno("Confirm Delete", f"Delete task '{task_title}'?"):
            self.manager.delete_task(task_id)
            self.refresh_task_list()
    
    def start_reminder_system(self):
        """Start background thread for checking reminders"""
        def check_reminders():
            while self.running:
                try:
                    now = datetime.now()
                    for task in self.manager.tasks.values():
                        if task.completed or not task.deadline:
                            continue
                        
                        try:
                            deadline = datetime.fromisoformat(task.deadline)
                            time_until = deadline - now
                            
                            # Notify if deadline is within 1 hour
                            if timedelta(0) < time_until < timedelta(hours=1):
                                self.show_notification(task)
                        except:
                            pass
                    
                    time.sleep(300)  # Check every 5 minutes
                except:
                    pass
        
        self.reminder_thread = threading.Thread(target=check_reminders, daemon=True)
        self.reminder_thread.start()
    
    def show_notification(self, task):
        """Show desktop notification using notify-send on Linux"""
        try:
            os.system(f'notify-send "Task Reminder" "{task.title} - Deadline approaching!" -u normal')
        except:
            pass
    
    def on_closing(self):
        """Handle window close"""
        self.running = False
        self.root.destroy()

def main():
    root = tk.Tk()
    app = TaskManagerGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == '__main__':
    main()
