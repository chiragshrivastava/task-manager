import { Component, EventEmitter, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './login.component.html',
  styleUrl: './login.component.scss',
})
export class LoginComponent {
  @Output() loggedIn = new EventEmitter<void>();

  username = 'admin';
  password = '';
  error = '';
  loading = false;

  constructor(private auth: AuthService) {}

  submit(): void {
    this.error = '';
    if (!this.username || !this.password) {
      this.error = 'Please enter both username and password.';
      return;
    }
    this.loading = true;
    this.auth.login(this.username, this.password).subscribe({
      next: () => {
        this.loading = false;
        this.loggedIn.emit();
      },
      error: () => {
        this.loading = false;
        this.error = 'Invalid credentials. Please try again.';
      },
    });
  }
}
