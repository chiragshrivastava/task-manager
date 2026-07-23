import { Component, EventEmitter, Input, OnChanges, Output, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Task, TaskStatus } from '../../models/task.model';

@Component({
  selector: 'app-task-form',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './task-form.component.html',
  styleUrl: './task-form.component.scss',
})
export class TaskFormComponent implements OnChanges {
  @Input() open = false;
  @Input() task: Task | null = null; // null = create mode
  @Input() serverErrors: Record<string, string[]> | null = null;

  @Output() save = new EventEmitter<Task>();
  @Output() close = new EventEmitter<void>();

  statuses: TaskStatus[] = ['Pending', 'In Progress', 'Completed'];

  model: Task = this.emptyTask();
  errors: Record<string, string> = {};

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['task']) {
      this.model = this.task ? { ...this.task } : this.emptyTask();
      this.errors = {};
    }
    if (changes['serverErrors'] && this.serverErrors) {
      for (const key of Object.keys(this.serverErrors)) {
        this.errors[key] = this.serverErrors[key][0];
      }
    }
    if (changes['open'] && this.open) {
      this.errors = {};
    }
  }

  emptyTask(): Task {
    return {
      title: '',
      description: '',
      status: 'Pending',
      due_date: '',
    };
  }

  validate(): boolean {
    this.errors = {};
    const title = this.model.title?.trim() ?? '';

    if (!title) {
      this.errors['title'] = 'Title is required.';
    } else if (title.length < 3) {
      this.errors['title'] = 'Title must be at least 3 characters.';
    }

    if (!this.model.due_date) {
      this.errors['due_date'] = 'Due date is required.';
    }

    if (!this.model.status) {
      this.errors['status'] = 'Status is required.';
    }

    return Object.keys(this.errors).length === 0;
  }

  submit(): void {
    if (!this.validate()) return;
    this.save.emit({ ...this.model, title: this.model.title.trim() });
  }

  onClose(): void {
    this.close.emit();
  }
}
