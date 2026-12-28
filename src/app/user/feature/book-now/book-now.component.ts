import { Component, Input } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { AuthService } from '../../guards/services/auth.service';
import { LoginComponent } from '../login/login.component';
import { BookingDialogComponent } from './booking-dialog/booking-dialog.component';

@Component({
  selector: 'app-book-now',
  templateUrl: './book-now.component.html',
  styleUrls: ['./book-now.component.scss'],
})
export class BookNowComponent {
  @Input() adId = 0;

  constructor(private dialog: MatDialog, private authService: AuthService) {}

  bookNow() {
    if (this.authService.IsLoggedIn()) {
      this.openBooking();
      return;
    }
    this.dialog
      .open(LoginComponent, { panelClass: 'dialog-white' })
      .afterClosed()
      .subscribe(() => {
        if (this.authService.IsLoggedIn()) {
          this.openBooking();
        }
      });
  }

  private openBooking() {
    this.dialog.open(BookingDialogComponent, { data: this.adId });
  }
}
