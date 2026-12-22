/**
 * Presentation Navigation System
 * Handles slide navigation, keyboard shortcuts, and direct slide access
 */

class Presentation {
  constructor() {
    this.slides = document.querySelectorAll('.slide');
    this.currentIndex = 0;
    this.totalSlides = this.slides.length;
    this.currentSlideDisplay = document.getElementById('currentSlide');
    this.totalDisplay = document.querySelector('.total');

    this.init();
  }

  init() {
    this.updateNav();
    this.attachEventListeners();
    this.updateView();
  }

  attachEventListeners() {
    // Navigation buttons
    document.querySelector('.nav__prev').addEventListener('click', () => this.prev());
    document.querySelector('.nav__next').addEventListener('click', () => this.next());

    // Keyboard navigation
    document.addEventListener('keydown', (e) => this.handleKeyboard(e));

    // Arrow key navigation
    document.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') this.next();
      if (e.key === 'ArrowLeft') this.prev();
    });

    // Click on slide number to prompt for jump
    this.currentSlideDisplay.addEventListener('click', () => {
      const slideNum = prompt(`Go to slide (1-${this.totalSlides}):`, this.currentIndex + 1);
      if (slideNum) {
        const num = parseInt(slideNum);
        if (num > 0 && num <= this.totalSlides) {
          this.goToSlide(num);
        }
      }
    });
  }

  handleKeyboard(event) {
    if (event.key === 'ArrowRight') this.next();
    if (event.key === 'ArrowLeft') this.prev();
  }

  next() {
    if (this.currentIndex < this.totalSlides - 1) {
      this.currentIndex++;
      this.updateView();
    }
  }

  prev() {
    if (this.currentIndex > 0) {
      this.currentIndex--;
      this.updateView();
    }
  }

  goToSlide(slideNum) {
    const index = slideNum - 1; // Convert from 1-based to 0-based
    if (index >= 0 && index < this.totalSlides) {
      this.currentIndex = index;
      this.updateView();
    }
  }

  updateView() {
    this.slides.forEach((slide, i) => {
      if (i === this.currentIndex) {
        slide.style.display = 'flex';
        // Trigger animation
        slide.style.animation = 'none';
        setTimeout(() => {
          slide.style.animation = 'fadeIn 0.6s ease-in-out';
        }, 10);
      } else {
        slide.style.display = 'none';
      }
    });
    this.updateNav();
  }

  updateNav() {
    // Update slide counter
    this.currentSlideDisplay.textContent = this.currentIndex + 1;
    this.totalDisplay.textContent = this.totalSlides;

    // Update button states
    const prevBtn = document.querySelector('.nav__prev');
    const nextBtn = document.querySelector('.nav__next');

    prevBtn.disabled = this.currentIndex === 0;
    nextBtn.disabled = this.currentIndex === this.totalSlides - 1;
  }
}

// Initialize presentation when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  window.presentation = new Presentation();
});
