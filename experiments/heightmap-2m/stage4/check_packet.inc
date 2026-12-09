      // Audit build only. Re-encode the same pointer draw in the same slot
      // and compare even the per-position state flag, before sending it.
      {
        qword_t saved[StaPipRetainedCommands::kMaxBlockQw];
        auto* end = currentPacket->next;
        auto* begin = end - entry->blockQw;
        __builtin_memcpy(saved,begin,entry->blockQw*16);
        currentPacket->next=begin;
        program->addBufferDataToPacket(currentPacket,buffers[i],prim,emitState);
        if(currentPacket->next!=end || __builtin_memcmp(saved,begin,entry->blockQw*16)) __builtin_trap();
        ++s4PacketChecks;
      }
