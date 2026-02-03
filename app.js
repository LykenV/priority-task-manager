// Task Manager Application
class TaskManager {
    constructor() {
        this.tasks = {};
        this.milestones = {};
        this.selectedTaskId = null;
        this.currentTab = 'available';
        this.notificationCheckInterval = null;
        this.notifiedTasks = new Set(); // Track which tasks we've already notified about
        
        this.loadTasks();
        this.loadMilestones();
        this.setupEventListeners();
        this.refreshTasks();
        this.startNotificationSystem();
    }

    setupEventListeners() {
        // Request notification permission
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }
    }

    // Task Management
    generateId() {
        return Date.now().toString() + Math.random().toString(36).substr(2, 9);
    }

    addTask(taskData) {
        const task = {
            id: this.generateId(),
            title: taskData.title,
            description: taskData.description || '',
            priority: taskData.priority || 'Medium',
            deadline: taskData.deadline || null,
            dependencies: taskData.dependencies || [],
            completed: false,
            createdAt: new Date().toISOString(),
            // New: Multi-step task support
            steps: taskData.steps || [],
            completedSteps: [],
            // New: Milestone association
            milestoneId: taskData.milestoneId || null
        };
        
        this.tasks[task.id] = task;
        this.saveTasks();
        return task;
    }

    addMilestone(milestoneData) {
        const milestone = {
            id: this.generateId(),
            title: milestoneData.title,
            description: milestoneData.description || '',
            targetDate: milestoneData.targetDate || null,
            color: milestoneData.color || '#dc143c',
            completed: false,
            createdAt: new Date().toISOString()
        };
        
        this.milestones[milestone.id] = milestone;
        this.saveMilestones();
        return milestone;
    }

    deleteMilestone(milestoneId) {
        if (!this.milestones[milestoneId]) return;
        
        // Remove milestone association from tasks
        Object.values(this.tasks).forEach(task => {
            if (task.milestoneId === milestoneId) {
                task.milestoneId = null;
            }
        });
        
        delete this.milestones[milestoneId];
        this.saveMilestones();
        this.saveTasks();
    }

    toggleMilestoneCompletion(milestoneId) {
        if (!this.milestones[milestoneId]) return;
        this.milestones[milestoneId].completed = !this.milestones[milestoneId].completed;
        this.saveMilestones();
    }

    getTasksForMilestone(milestoneId) {
        return Object.values(this.tasks).filter(task => task.milestoneId === milestoneId);
    }

    getMilestoneProgress(milestoneId) {
        const tasks = this.getTasksForMilestone(milestoneId);
        if (tasks.length === 0) return 0;
        const completed = tasks.filter(t => t.completed).length;
        return Math.round((completed / tasks.length) * 100);
    }

    toggleStep(taskId, stepIndex) {
        const task = this.tasks[taskId];
        if (!task || !task.steps[stepIndex]) return;
        
        const stepId = task.steps[stepIndex].id;
        const completedIndex = task.completedSteps.indexOf(stepId);
        
        if (completedIndex > -1) {
            task.completedSteps.splice(completedIndex, 1);
        } else {
            task.completedSteps.push(stepId);
        }
        
        // Auto-complete task if all steps are done
        if (task.steps.length > 0 && task.completedSteps.length === task.steps.length) {
            task.completed = true;
        } else if (task.completed && task.completedSteps.length < task.steps.length) {
            task.completed = false;
        }
        
        this.saveTasks();
    }

    getTaskProgress(taskId) {
        const task = this.tasks[taskId];
        if (!task || task.steps.length === 0) return null;
        return Math.round((task.completedSteps.length / task.steps.length) * 100);
    }

    deleteTask(taskId) {
        if (!this.tasks[taskId]) return;
        
        // Remove from other tasks' dependencies
        Object.values(this.tasks).forEach(task => {
            if (task.dependencies.includes(taskId)) {
                task.dependencies = task.dependencies.filter(id => id !== taskId);
            }
        });
        
        delete this.tasks[taskId];
        this.saveTasks();
    }

    toggleTaskCompletion(taskId) {
        if (!this.tasks[taskId]) return;
        
        this.tasks[taskId].completed = !this.tasks[taskId].completed;
        this.saveTasks();
    }

    isTaskAvailable(taskId) {
        const task = this.tasks[taskId];
        if (!task || task.completed) return false;
        
        // Check if all dependencies are completed
        return task.dependencies.every(depId => 
            this.tasks[depId] && this.tasks[depId].completed
        );
    }

    getAvailableTasks() {
        return Object.values(this.tasks)
            .filter(task => !task.completed && this.isTaskAvailable(task.id))
            .sort((a, b) => {
                const priorityOrder = { High: 0, Medium: 1, Low: 2 };
                return priorityOrder[a.priority] - priorityOrder[b.priority];
            });
    }

    getBlockedTasks() {
        return Object.values(this.tasks)
            .filter(task => !task.completed && !this.isTaskAvailable(task.id))
            .sort((a, b) => {
                const priorityOrder = { High: 0, Medium: 1, Low: 2 };
                return priorityOrder[a.priority] - priorityOrder[b.priority];
            });
    }

    getCompletedTasks() {
        return Object.values(this.tasks)
            .filter(task => task.completed)
            .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
    }

    getBlockingTasks(taskId) {
        const task = this.tasks[taskId];
        if (!task) return [];
        
        return task.dependencies
            .map(depId => this.tasks[depId])
            .filter(depTask => depTask && !depTask.completed)
            .map(depTask => depTask.title);
    }

    // Storage
    saveTasks() {
        localStorage.setItem('taskManagerData', JSON.stringify(this.tasks));
    }

    loadTasks() {
        const data = localStorage.getItem('taskManagerData');
        if (data) {
            try {
                this.tasks = JSON.parse(data);
            } catch (e) {
                console.error('Error loading tasks:', e);
                this.tasks = {};
            }
        }
    }

    saveMilestones() {
        localStorage.setItem('taskManagerMilestones', JSON.stringify(this.milestones));
    }

    loadMilestones() {
        const data = localStorage.getItem('taskManagerMilestones');
        if (data) {
            try {
                this.milestones = JSON.parse(data);
            } catch (e) {
                console.error('Error loading milestones:', e);
                this.milestones = {};
            }
        }
    }

    // Notification System
    startNotificationSystem() {
        // Check every minute for upcoming deadlines
        this.notificationCheckInterval = setInterval(() => {
            this.checkDeadlines();
        }, 60000); // 60 seconds
        
        // Initial check
        this.checkDeadlines();
    }

    checkDeadlines() {
        const now = new Date();
        
        Object.values(this.tasks).forEach(task => {
            if (task.completed || !task.deadline) return;
            
            const deadline = new Date(task.deadline);
            const timeUntil = deadline - now;
            const hoursUntil = timeUntil / (1000 * 60 * 60);
            
            // Create a unique key for this notification
            const notificationKey = `${task.id}-${Math.floor(hoursUntil)}`;
            
            // Notify if deadline is within 1 hour and we haven't notified for this time window
            if (hoursUntil > 0 && hoursUntil <= 1 && !this.notifiedTasks.has(notificationKey)) {
                this.sendNotification(task, hoursUntil);
                this.notifiedTasks.add(notificationKey);
            }
            
            // Notify if deadline is within 24 hours (once per task)
            const dayNotificationKey = `${task.id}-day`;
            if (hoursUntil > 1 && hoursUntil <= 24 && !this.notifiedTasks.has(dayNotificationKey)) {
                this.sendNotification(task, hoursUntil);
                this.notifiedTasks.add(dayNotificationKey);
            }
            
            // Clean up old notification keys if deadline has passed
            if (timeUntil < 0) {
                this.notifiedTasks.forEach(key => {
                    if (key.startsWith(task.id)) {
                        this.notifiedTasks.delete(key);
                    }
                });
            }
        });
    }

    sendNotification(task, hoursUntil) {
        if ('Notification' in window && Notification.permission === 'granted') {
            const minutesUntil = Math.round(hoursUntil * 60);
            let timeText;
            
            if (hoursUntil < 1) {
                timeText = `${minutesUntil} minute${minutesUntil !== 1 ? 's' : ''}`;
            } else {
                const hours = Math.floor(hoursUntil);
                timeText = `${hours} hour${hours !== 1 ? 's' : ''}`;
            }
            
            const notification = new Notification('Task Deadline Approaching!', {
                body: `"${task.title}" is due in ${timeText}`,
                icon: 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="40" fill="%23e74c3c"/><text x="50" y="65" font-size="50" text-anchor="middle" fill="white">⚠</text></svg>',
                tag: task.id,
                requireInteraction: false
            });
            
            notification.onclick = () => {
                window.focus();
                notification.close();
            };
        }
    }

    // UI Updates
    updateStats() {
        const total = Object.keys(this.tasks).length;
        const available = this.getAvailableTasks().length;
        const blocked = this.getBlockedTasks().length;
        const completed = this.getCompletedTasks().length;
        
        document.getElementById('stats-text').textContent = 
            `Total: ${total} | Available: ${available} | Blocked: ${blocked} | Done: ${completed}`;
    }

    refreshTasks() {
        this.renderTaskList('available', this.getAvailableTasks());
        this.renderTaskList('blocked', this.getBlockedTasks());
        this.renderTaskList('completed', this.getCompletedTasks());
        this.updateStats();
    }

    renderTaskList(listType, tasks) {
        const contentDiv = document.getElementById(`${listType}-content`);
        
        if (tasks.length === 0) {
            contentDiv.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📭</div>
                    <div class="empty-state-text">No tasks here</div>
                </div>
            `;
            return;
        }
        
        contentDiv.innerHTML = tasks.map(task => {
            const blockingTasks = this.getBlockingTasks(task.id);
            const blockingText = blockingTasks.length > 0 
                ? `Waiting on: ${blockingTasks.slice(0, 2).join(', ')}${blockingTasks.length > 2 ? '...' : ''}`
                : '-';
            
            const deadlineText = task.deadline 
                ? this.formatDeadline(task.deadline)
                : '-';
            
            const isUrgent = task.deadline && this.isDeadlineUrgent(task.deadline);
            
            // Get progress bar HTML if task has steps
            const progressHtml = this.getProgressBarHtml(task);
            
            // Get milestone info
            const milestoneHtml = task.milestoneId && this.milestones[task.milestoneId]
                ? `<span class="task-milestone" style="color: ${this.milestones[task.milestoneId].color}">🎯 ${this.escapeHtml(this.milestones[task.milestoneId].title)}</span>`
                : '';
            
            return `
                <div class="task-item priority-${task.priority.toLowerCase()} ${this.selectedTaskId === task.id ? 'selected' : ''}"
                     onclick="taskManager.selectTask('${task.id}')"
                     ondblclick="taskManager.toggleTaskCompletion('${task.id}'); taskManager.refreshTasks();">
                    <div class="task-status">${task.completed ? '✓' : '○'}</div>
                    <div class="task-priority priority-${task.priority.toLowerCase()}">${task.priority}</div>
                    <div>
                        <div class="task-title">${this.escapeHtml(task.title)}</div>
                        ${task.description ? `<div class="task-description">${this.escapeHtml(task.description)}</div>` : ''}
                        ${milestoneHtml}
                        ${progressHtml}
                    </div>
                    <div class="task-deadline ${isUrgent ? 'urgent' : ''}">${deadlineText}</div>
                    <div class="task-deps">${blockingText}</div>
                </div>
            `;
        }).join('');
        
        // Add click handlers for step checkboxes
        this.attachStepHandlers();
    }

    getProgressBarHtml(task) {
        if (!task.steps || task.steps.length === 0) return '';
        
        const progress = this.getTaskProgress(task.id);
        const completedCount = task.completedSteps.length;
        const totalCount = task.steps.length;
        
        return `
            <div class="task-progress-container">
                <div class="progress-header">
                    <span class="progress-label">Progress: ${completedCount}/${totalCount} steps</span>
                    <span class="progress-percentage">${progress}%</span>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${progress}%"></div>
                </div>
                <div class="task-steps">
                    ${task.steps.map((step, index) => {
                        const isCompleted = task.completedSteps.includes(step.id);
                        return `
                            <div class="step-item ${isCompleted ? 'completed' : ''}" 
                                 onclick="event.stopPropagation(); taskManager.toggleStep('${task.id}', ${index}); taskManager.refreshTasks();">
                                <span class="step-checkbox">${isCompleted ? '✓' : '○'}</span>
                                <span class="step-title">${this.escapeHtml(step.title)}</span>
                            </div>
                        `;
                    }).join('')}
                </div>
            </div>
        `;
    }

    attachStepHandlers() {
        // Step handlers are now inline in the HTML
    }

    formatDeadline(deadline) {
        const date = new Date(deadline);
        const now = new Date();
        const diff = date - now;
        
        if (diff < 0) {
            return '⚠️ OVERDUE';
        }
        
        const hours = diff / (1000 * 60 * 60);
        const days = Math.floor(hours / 24);
        
        if (days > 0) {
            return `${days}d ${Math.floor(hours % 24)}h`;
        } else if (hours > 1) {
            return `${Math.floor(hours)}h`;
        } else {
            const minutes = Math.floor(diff / (1000 * 60));
            return `${minutes}m`;
        }
    }

    isDeadlineUrgent(deadline) {
        const date = new Date(deadline);
        const now = new Date();
        const diff = date - now;
        const hours = diff / (1000 * 60 * 60);
        
        return hours > 0 && hours <= 24;
    }

    selectTask(taskId) {
        this.selectedTaskId = taskId;
        this.refreshTasks();
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Global instance
let taskManager;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    taskManager = new TaskManager();
});

// UI Functions
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');
    
    // Update task lists
    document.querySelectorAll('.task-list').forEach(list => {
        list.classList.remove('active');
    });
    document.getElementById(`${tabName}-tasks`).classList.add('active');
    
    taskManager.currentTab = tabName;
    
    // Refresh milestones if switching to that tab
    if (tabName === 'milestones') {
        renderMilestones();
    }
}

let stepCounter = 0;

function addTaskStep() {
    const stepsList = document.getElementById('steps-list');
    const stepId = `step-${Date.now()}-${stepCounter++}`;
    
    const stepItem = document.createElement('div');
    stepItem.className = 'step-input-item';
    stepItem.innerHTML = `
        <input type="text" placeholder="Enter step description..." data-step-id="${stepId}">
        <button onclick="this.parentElement.remove()">✖</button>
    `;
    
    stepsList.appendChild(stepItem);
}

function openAddTaskModal() {
    const modal = document.getElementById('add-task-modal');
    modal.classList.add('active');
    
    // Populate dependencies list
    const depList = document.getElementById('dependencies-list');
    const availableTasks = Object.values(taskManager.tasks).filter(t => !t.completed);
    
    if (availableTasks.length === 0) {
        depList.innerHTML = '<div style="color: var(--text-dim); padding: 10px;">No tasks available as dependencies</div>';
    } else {
        depList.innerHTML = availableTasks.map(task => `
            <div class="dependency-item">
                <input type="checkbox" id="dep-${task.id}" value="${task.id}">
                <label for="dep-${task.id}">${taskManager.escapeHtml(task.title)} (${task.priority})</label>
            </div>
        `).join('');
    }
    
    // Populate milestones dropdown
    const milestoneSelect = document.getElementById('task-milestone');
    const milestones = Object.values(taskManager.milestones).filter(m => !m.completed);
    
    milestoneSelect.innerHTML = '<option value="">None</option>' + 
        milestones.map(m => `<option value="${m.id}">${taskManager.escapeHtml(m.title)}</option>`).join('');
    
    // Clear steps list
    document.getElementById('steps-list').innerHTML = '';
    stepCounter = 0;
    
    // Focus on title input
    document.getElementById('task-title').focus();
}

function closeAddTaskModal() {
    const modal = document.getElementById('add-task-modal');
    modal.classList.remove('active');
    
    // Clear form
    document.getElementById('task-title').value = '';
    document.getElementById('task-description').value = '';
    document.getElementById('task-priority').value = 'Medium';
    document.getElementById('task-deadline').value = '';
    document.getElementById('steps-list').innerHTML = '';
}

function saveTask() {
    const title = document.getElementById('task-title').value.trim();
    
    if (!title) {
        alert('Task title is required!');
        return;
    }
    
    const description = document.getElementById('task-description').value.trim();
    const priority = document.getElementById('task-priority').value;
    const deadline = document.getElementById('task-deadline').value || null;
    const milestoneId = document.getElementById('task-milestone').value || null;
    
    // Get selected dependencies
    const dependencies = Array.from(document.querySelectorAll('#dependencies-list input:checked'))
        .map(input => input.value);
    
    // Get steps
    const stepInputs = document.querySelectorAll('#steps-list input');
    const steps = Array.from(stepInputs)
        .map(input => ({
            id: input.getAttribute('data-step-id'),
            title: input.value.trim()
        }))
        .filter(step => step.title);
    
    taskManager.addTask({
        title,
        description,
        priority,
        deadline,
        dependencies,
        steps,
        milestoneId
    });
    
    taskManager.refreshTasks();
    closeAddTaskModal();
}

function openAddMilestoneModal() {
    const modal = document.getElementById('add-milestone-modal');
    modal.classList.add('active');
    document.getElementById('milestone-title').focus();
}

function closeAddMilestoneModal() {
    const modal = document.getElementById('add-milestone-modal');
    modal.classList.remove('active');
    
    // Clear form
    document.getElementById('milestone-title').value = '';
    document.getElementById('milestone-description').value = '';
    document.getElementById('milestone-target-date').value = '';
    document.getElementById('milestone-color').value = '#dc143c';
}

function saveMilestone() {
    const title = document.getElementById('milestone-title').value.trim();
    
    if (!title) {
        alert('Milestone title is required!');
        return;
    }
    
    const description = document.getElementById('milestone-description').value.trim();
    const targetDate = document.getElementById('milestone-target-date').value || null;
    const color = document.getElementById('milestone-color').value;
    
    taskManager.addMilestone({
        title,
        description,
        targetDate,
        color
    });
    
    closeAddMilestoneModal();
    
    // Switch to milestones tab if not already there
    if (taskManager.currentTab !== 'milestones') {
        document.querySelectorAll('.tab-button').forEach((btn, index) => {
            if (index === 3) btn.click(); // Click milestones tab
        });
    } else {
        renderMilestones();
    }
}

function renderMilestones() {
    const container = document.getElementById('milestones-content');
    const milestones = Object.values(taskManager.milestones);
    
    if (milestones.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">🎯</div>
                <div class="empty-state-text">No milestones yet. Create one to track your progress!</div>
            </div>
        `;
        return;
    }
    
    container.innerHTML = milestones.map(milestone => {
        const progress = taskManager.getMilestoneProgress(milestone.id);
        const tasks = taskManager.getTasksForMilestone(milestone.id);
        const targetDate = milestone.targetDate ? new Date(milestone.targetDate).toLocaleDateString() : 'No target date';
        
        return `
            <div class="milestone-card" style="border-left-color: ${milestone.color}">
                <div class="milestone-header">
                    <div class="milestone-title-section">
                        <div class="milestone-title" style="color: ${milestone.color}">${taskManager.escapeHtml(milestone.title)}</div>
                        ${milestone.description ? `<div class="milestone-description">${taskManager.escapeHtml(milestone.description)}</div>` : ''}
                        <div class="milestone-meta">
                            <span>📅 ${targetDate}</span>
                            <span>📊 ${tasks.length} tasks</span>
                            <span>✓ ${progress}% complete</span>
                        </div>
                    </div>
                    <div class="milestone-actions">
                        <button class="btn-secondary" onclick="taskManager.deleteMilestone('${milestone.id}'); renderMilestones();">🗑️</button>
                    </div>
                </div>
                
                <div class="milestone-progress">
                    <div class="milestone-progress-bar">
                        <div class="milestone-progress-fill" style="width: ${progress}%; background: linear-gradient(90deg, ${milestone.color}, ${milestone.color}dd);"></div>
                    </div>
                </div>
                
                ${tasks.length > 0 ? `
                    <div class="milestone-tasks">
                        <div class="milestone-tasks-header">Associated Tasks</div>
                        ${tasks.map(task => `
                            <div class="milestone-task-item ${task.completed ? 'completed' : ''}">
                                <span>${task.completed ? '✓' : '○'}</span>
                                <span>${taskManager.escapeHtml(task.title)}</span>
                            </div>
                        `).join('')}
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
}

function deleteSelectedTask() {
    if (!taskManager.selectedTaskId) {
        alert('Please select a task to delete');
        return;
    }
    
    const task = taskManager.tasks[taskManager.selectedTaskId];
    if (!task) return;
    
    if (confirm(`Delete task "${task.title}"?`)) {
        taskManager.deleteTask(taskManager.selectedTaskId);
        taskManager.selectedTaskId = null;
        taskManager.refreshTasks();
    }
}

function refreshTasks() {
    taskManager.refreshTasks();
}

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + N = New Task
    if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
        e.preventDefault();
        openAddTaskModal();
    }
    
    // Delete key = Delete selected task
    if (e.key === 'Delete' && taskManager.selectedTaskId) {
        e.preventDefault();
        deleteSelectedTask();
    }
    
    // Escape = Close modal
    if (e.key === 'Escape') {
        closeAddTaskModal();
    }
});