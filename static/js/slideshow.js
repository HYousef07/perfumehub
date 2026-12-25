// Scently: homepage slideshow (KAN-84). Changes the picture every few seconds.
(function () {
    const slideshow = document.getElementById('hero-slides');
    const button = document.getElementById('slideshow-pause');

    if (!slideshow || !button) return;

    const icon = button.querySelector('i');
    const pictures = slideshow.querySelector('.carousel-inner');
    let playing;
    let sliding = false;

    function setPlaying(play) {
        playing = play;

        bootstrap.Carousel.getInstance(slideshow)?.dispose();
        new bootstrap.Carousel(slideshow, {
            interval: play ? 3000 : false,
            ride: play ? 'carousel' : false,
            pause: false,
        });

        slideshow.classList.toggle('is-playing', play);
        icon.className = play ? 'fa-solid fa-pause' : 'fa-solid fa-play';
        button.setAttribute('aria-label', play ? 'Pause slideshow' : 'Play slideshow');

        // Screen readers only announce pictures the user changes themselves
        pictures.setAttribute('aria-live', play ? 'off' : 'polite');
    }

    slideshow.addEventListener('slide.bs.carousel', () => { sliding = true; });
    slideshow.addEventListener('slid.bs.carousel', () => { sliding = false; });

    button.addEventListener('click', function () {
        if (sliding) {
            // Let the picture finish moving first
            slideshow.addEventListener('slid.bs.carousel', () => setPlaying(!playing), { once: true });
        } else {
            setPlaying(!playing);
        }
    });

    button.hidden = false;

    // With animations turned off, Bootstrap swaps the pictures without sliding
    setPlaying(true);
}());
