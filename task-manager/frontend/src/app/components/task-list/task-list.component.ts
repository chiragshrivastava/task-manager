import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subject, debounceTime, distinctUntilChanged } from 'rxjs';
import { TaskService } from '../../services/task.service';
import { AuthService } from '../../services/auth.service';
import { Task, TaskStatus } from '../../models/task.model';
import { TaskFormComponent } from '../task-form/task-form.component';

@Component({
  selector: 'app-task-list',
  standalone: true,
  imports: [CommonModule, FormsModule, TaskFormComponent],
  templateUrl: './task-list.component.html',
  styleUrl: './task-list.component.scss',
})
export class TaskListComponent implements OnInit {
  tasks: Task[] = [];
  loading = false;
  errorMsg = '';

  // filters
  searchTerm = '';
  statusFilter: TaskStatus | '' = '';
  private searchSubject = new Subject<string>();

  // pagination
  page = 1;
  pageSize = 10;
  totalCount = 0;

  // modal state
  formOpen = false;
  editingTask: Task | null = null;
  serverErrors: Record<string, string[]> | null = null;

  // delete confirm
  taskPendingDelete: Task | null = null;

  statuses: TaskStatus[] = ['Pending', 'In Progress', 'Completed'];

  constructor(private taskService: TaskService, public auth: AuthService) {}

  ngOnInit(): void {
    this.searchSubject.pipe(debounceTime(350), distinctUntilChanged()).subscribe(() => {
      this.page = 1;
      this.fetchTasks();
    });
    this.fetchTasks();
  }

  fetchTasks(): void {
    this.loading = true;
    this.errorMsg = '';
    this.taskService
      .list({
        search: this.searchTerm || undefined,
        status: this.statusFilter || undefined,
        page: this.page,
      })
      .subscribe({
        next: (res) => {
          this.tasks = res.results;
          this.totalCount = res.count;
          this.loading = false;
        },
        error: () => {
          this.loading = false;
          this.errorMsg = 'Could not load tasks. Please check your connection or login again.';
        },
      });
  }

  onSearchChange(value: string): void {
    this.searchTerm = value;
    this.searchSubject.next(value);
  }

  onStatusFilterChange(): void {
    this.page = 1;
    this.fetchTasks();
  }

  get totalPages(): number {
    return Math.max(1, Math.ceil(this.totalCount / this.pageSize));
  }

  goToPage(p: number): void {
    if (p < 1 || p > this.totalPages) return;
    this.page = p;
    this.fetchTasks();
  }

  openCreate(): void {
    this.editingTask = null;
    this.serverErrors = null;
    this.formOpen = true;
  }

  openEdit(task: Task): void {
    this.editingTask = task;
    this.serverErrors = null;
    this.formOpen = true;
  }

  closeForm(): void {
    this.formOpen = false;
    this.editingTask = null;
    this.serverErrors = null;
  }

  handleSave(task: Task): void {
    const isEdit = !!this.editingTask?.id;
    const request = isEdit
      ? this.taskService.update(this.editingTask!.id!, task)
      : this.taskService.create(task);

    request.subscribe({
      next: () => {
        this.closeForm();
        this.fetchTasks();
      },
      error: (err) => {
        this.serverErrors = err?.error ?? null;
      },
    });
  }

  confirmDelete(task: Task): void {
    this.taskPendingDelete = task;
  }

  cancelDelete(): void {
    this.taskPendingDelete = null;
  }

  performDelete(): void {
    if (!this.taskPendingDelete?.id) return;
    this.taskService.delete(this.taskPendingDelete.id).subscribe({
      next: () => {
        this.taskPendingDelete = null;
        if (this.tasks.length === 1 && this.page > 1) {
          this.page -= 1;
        }
        this.fetchTasks();
      },
      error: () => {
        this.errorMsg = 'Failed to delete task. Please try again.';
        this.taskPendingDelete = null;
      },
    });
  }

  statusClass(status: TaskStatus): string {
    return {
      Pending: 'badge-pending',
      'In Progress': 'badge-progress',
      Completed: 'badge-completed',
    }[status];
  }

  logout(): void {
    this.auth.logout();
  }
}
