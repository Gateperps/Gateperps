import { createRouter, createWebHistory } from "vue-router";
import Console from "@/views/Console.vue";
import Compose from "@/views/Compose.vue";
import Market from "@/views/Market.vue";
import Defense from "@/views/Defense.vue";

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "Console", component: Console },
    { path: "/compose", name: "Compose", component: Compose },
    { path: "/market", name: "Market", component: Market },
    { path: "/defense", name: "Defense", component: Defense },
  ],
});
