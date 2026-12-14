const menuButton = document.getElementById("adminMenuButton");
const sidebar = document.getElementById("adminSidebar");
const overlay = document.getElementById("adminOverlay");


/* Open sidebar */

function openSidebar() {

    sidebar.classList.add("open");
    overlay.classList.add("show");

}


/* Close sidebar */

function closeSidebar() {

    sidebar.classList.remove("open");
    overlay.classList.remove("show");

}


/* Menu button */

menuButton.addEventListener("click", function () {

    openSidebar();

});


/* Overlay */

overlay.addEventListener("click", function () {

    closeSidebar();

});


/* =========================
   SWIPE GESTURES
========================= */

let startX = 0;
let startY = 0;


document.addEventListener("touchstart", function (event) {

    startX = event.touches[0].clientX;
    startY = event.touches[0].clientY;

});


document.addEventListener("touchend", function (event) {

    const endX = event.changedTouches[0].clientX;
    const endY = event.changedTouches[0].clientY;

    const differenceX = endX - startX;
    const differenceY = endY - startY;


    /* Ignore mostly vertical swipes */

    if (Math.abs(differenceY) > Math.abs(differenceX)) {
        return;
    }


    /* Swipe right from left edge */

    if (
        startX < 50 &&
        differenceX > 80 &&
        !sidebar.classList.contains("open")
    ) {

        openSidebar();

    }


    /* Swipe left while sidebar is open */

    if (
        sidebar.classList.contains("open") &&
        differenceX < -80
    ) {

        closeSidebar();

    }

});