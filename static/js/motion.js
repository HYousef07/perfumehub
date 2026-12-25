// Scently: micro-interactions (KAN-85). Works together with css/motion.css.
(function () {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const mouse = window.matchMedia('(hover: hover) and (pointer: fine)');

    const canFollowMouse = () => mouse.matches && !reducedMotion.matches;

    // Skeleton handoff ------------------------------------------------------
    document.querySelectorAll('.product-media img').forEach(function (image) {
        if (image.complete) return;

        const media = image.closest('.product-media');
        const done = () => media.classList.remove('is-loading');

        media.classList.add('is-loading');
        image.addEventListener('load', done);
        image.addEventListener('error', done);
    });

    // Add to Cart without reloading the page --------------------------------
    function updateCart(count) {
        const link = document.getElementById('cart-link');
        const badge = link.querySelector('.cart-badge');

        link.setAttribute('aria-label', `Cart, ${count} item${count === 1 ? '' : 's'}`);
        badge.textContent = count;
        badge.hidden = false;
        badge.classList.remove('is-changed');
        void badge.offsetWidth; // restarts the animation
        badge.classList.add('is-changed');
    }

    document.querySelectorAll('[data-add-to-cart]').forEach(function (form) {
        const button = form.querySelector('.btn-progress');
        const label = button.textContent;
        let busy = false;
        let resetTimer;

        form.addEventListener('submit', async function (event) {
            event.preventDefault();

            if (busy) return;

            busy = true;
            clearTimeout(resetTimer);
            button.classList.remove('is-done');
            button.classList.add('is-loading');

            try {
                const response = await fetch(form.action, {
                    method: 'POST',
                    headers: { Accept: 'application/json' },
                    body: new FormData(form),
                });

                if (!response.ok) throw new Error(`Add to cart failed: ${response.status}`);

                const data = await response.json();

                updateCart(data.cart_item_count);
                document.getElementById('cart-status').textContent =
                    `${data.message}. ${data.cart_item_count} in cart.`;
                button.classList.add('is-done');
                button.textContent = 'Added';

                resetTimer = setTimeout(function () {
                    button.classList.remove('is-done');
                    button.textContent = label;
                }, 1600);
            } catch (error) {
                // Send the form the normal way, which opens the cart page
                form.submit();
            } finally {
                busy = false;
                button.classList.remove('is-loading');
            }
        });
    });

    // Hold to confirm -------------------------------------------------------
    // Holding for a second confirms. A normal click or the keyboard asks instead.
    document.querySelectorAll('[data-hold]').forEach(function (button) {
        const text = button.querySelector('[data-hold-text]');
        const label = text.textContent;
        let timer;
        let held = false;

        function stop() {
            clearTimeout(timer);
            button.classList.remove('is-holding');
            text.textContent = label;
        }

        button.addEventListener('pointerdown', function (event) {
            if (event.button !== 0) return;

            held = false;
            button.classList.add('is-holding');
            text.textContent = 'Hold to delete';

            timer = setTimeout(function () {
                held = true;
                button.form.submit();
            }, 1000);
        });

        ['pointerup', 'pointerleave', 'pointercancel'].forEach(function (name) {
            button.addEventListener(name, stop);
        });

        // A long press on a phone would open the browser's own menu
        button.addEventListener('contextmenu', (event) => event.preventDefault());

        button.addEventListener('click', function (event) {
            if (held || !window.confirm(button.dataset.hold)) event.preventDefault();
        });
    });

    // Origin-aware menus ----------------------------------------------------
    document.querySelectorAll('.site-header .dropdown').forEach(function (dropdown) {
        dropdown.addEventListener('show.bs.dropdown', function () {
            const menu = dropdown.querySelector('.dropdown-menu');
            const isRight = menu.classList.contains('dropdown-menu-end');

            menu.style.setProperty('--menu-origin', isRight ? 'top right' : 'top left');
        });
    });

    // Search expand ---------------------------------------------------------
    const search = document.getElementById('nav-search');

    if (search) {
        const toggle = document.querySelector('[data-bs-target="#nav-search"]');

        search.addEventListener('shown.bs.collapse', function () {
            search.querySelector('input').focus();
        });

        search.addEventListener('keydown', function (event) {
            if (event.key !== 'Escape') return;

            bootstrap.Collapse.getOrCreateInstance(search, { toggle: false }).hide();
            toggle.focus();
        });
    }

    // Magnetic button: moves up to 6px towards the mouse ---------------------
    document.querySelectorAll('.btn-magnetic').forEach(function (button) {
        button.addEventListener('pointermove', function (event) {
            if (!canFollowMouse()) return;

            const box = button.getBoundingClientRect();
            const x = (event.clientX - box.left) / box.width - 0.5;
            const y = (event.clientY - box.top) / box.height - 0.5;
            const limit = (value) => Math.max(-6, Math.min(6, value * 12));

            button.classList.add('is-pulled');
            button.style.setProperty('--pull-x', `${limit(x)}px`);
            button.style.setProperty('--pull-y', `${limit(y)}px`);
        });

        button.addEventListener('pointerleave', function () {
            button.classList.remove('is-pulled');
            button.style.removeProperty('--pull-x');
            button.style.removeProperty('--pull-y');
        });
    });

    // Velocity tilt: a faster mouse tilts the picture more, up to 3 degrees --
    document.querySelectorAll('[data-tilt]').forEach(function (picture) {
        let last = null;
        let settleTimer;

        function settle() {
            picture.style.removeProperty('--tilt-x');
            picture.style.removeProperty('--tilt-y');
        }

        picture.addEventListener('pointermove', function (event) {
            if (!canFollowMouse()) return;

            if (last) {
                const time = Math.max(event.timeStamp - last.time, 1);
                const tilt = (distance) => Math.max(-3, Math.min(3, (distance / time) * 3));

                picture.style.setProperty('--tilt-y', `${tilt(event.clientX - last.x)}deg`);
                picture.style.setProperty('--tilt-x', `${tilt(last.y - event.clientY)}deg`);
            }

            last = { x: event.clientX, y: event.clientY, time: event.timeStamp };
            clearTimeout(settleTimer);
            settleTimer = setTimeout(settle, 120);
        });

        picture.addEventListener('pointerleave', function () {
            last = null;
            settle();
        });
    });
}());
