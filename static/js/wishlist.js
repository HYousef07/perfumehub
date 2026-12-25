// Scently: saves and removes wishlist perfumes without reloading (KAN-86)
document.querySelectorAll('[data-wishlist]').forEach(function (form) {
    const heart = form.querySelector('.heart');
    let busy = false;

    form.addEventListener('submit', async function (event) {
        event.preventDefault();

        if (busy) return;

        busy = true;

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                headers: { Accept: 'application/json' },
                body: new FormData(form),
            });

            if (!response.ok) throw new Error(`Wishlist failed: ${response.status}`);

            const data = await response.json();

            heart.setAttribute('aria-pressed', data.saved);
        } catch (error) {
            // Send the form the normal way, for example when the user was signed out
            form.submit();
        } finally {
            busy = false;
        }
    });
});
