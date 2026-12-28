import { Component } from '@angular/core';
import { MatSnackBar } from '@angular/material/snack-bar';
import { BookingInterface } from '../../feature/interfaces/booking.interface';
import { BookingService } from '../../feature/services/booking.service';

@Component({
  selector: 'app-bookings',
  templateUrl: './bookings.component.html',
})
export class BookingsComponent {
  bookings: BookingInterface[] = [];

  constructor(
    private bookingService: BookingService,
    private snackBar: MatSnackBar
  ) {}

  ngOnInit() {
    this.fetchBookings();
  }

  fetchBookings() {
    this.bookingService.fetchBookings().subscribe({
      next: (bookings) => (this.bookings = bookings),
      error: () => this.openSnackBar('Could not load bookings'),
    });
  }

  cancel(booking: BookingInterface) {
    this.bookingService.cancel(booking.reservationId).subscribe({
      next: () => {
        this.openSnackBar('Booking Cancelled');
        this.fetchBookings();
      },
      error: (err) =>
        this.openSnackBar(err.error?.message ?? 'Booking not cancelled'),
    });
  }

  openSnackBar(msg: string, cls = 'snackbar') {
    this.snackBar.open(msg, 'Close', {
      duration: 5000,
      panelClass: [cls],
    });
  }
}
